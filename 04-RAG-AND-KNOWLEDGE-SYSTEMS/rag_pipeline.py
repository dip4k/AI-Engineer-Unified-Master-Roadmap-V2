"""Offline-reproducible Python 3.12+ RAG & Knowledge Pipeline for Module M04 (P2).

Implements the Insurance Claims AI Tenant-Aware Knowledge Assistant (P2)
core mechanics using Python stdlib only:
1. Structure-aware chunking with heading/table/page preservation, SHA-256
   deduplication, and document versioning (CDC incremental sync).
2. Contextual prefix enrichment (Contextual Retrieval pattern).
3. Okapi BM25 lexical baseline + deterministic dense vector index (with
   Matryoshka truncation & binary quantization rescoring) + RRF fusion.
4. Strict tenant/ACL filter-before-retrieval & iterative scan simulation
   (contrasting post-filter recall collapse against pre-filter/iterative scan).
5. Cross-encoder-style joint query-chunk reranker.
6. GDPR tombstone deletion & physical compaction.
7. IR evaluation metrics (Recall@K, Precision@K, MRR, nDCG@K).
8. Grounded citation & abstention formatter with Anthropic Citations API
   index validation (0-indexed char/block, 1-indexed PDF page) and
   ``output_config.format`` incompatibility guard.

Optional third-party SDKs (``anthropic``, ``docling``, ``qdrant_client``,
``pgvector``, ``ranx``, ``ragas``) are never imported at module load time.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
import hashlib
import math
import re
from typing import Any, Callable, Iterable, Literal, Sequence


SourceType = Literal["text", "pdf", "custom"]
CitationLocationType = Literal[
    "char_location",
    "page_location",
    "content_block_location",
]

_TOKEN_RE = re.compile(r"[a-z0-9]+(?:[-_][a-z0-9]+)*")


def tokenize(text: str) -> list[str]:
    """Lowercase alphanumeric tokenizer for BM25 and deterministic embeddings."""
    return _TOKEN_RE.findall(text.lower())


def sha256_text(text: str) -> str:
    """Return hex SHA-256 digest of normalized text for deduplication."""
    normalized = " ".join(text.split())
    return hashlib.sha256(normalized.encode("utf-8")).hexdigest()


# ---------------------------------------------------------------------------
# 1. Ingestion, Structure-Aware Chunking, Versioning & Deduplication
# ---------------------------------------------------------------------------


@dataclass(frozen=True, slots=True)
class DocumentRecord:
    """Source document ingested into the P2 knowledge base."""

    doc_id: str
    tenant_id: str
    title: str
    content: str
    version: int = 1
    acl_roles: frozenset[str] = field(default_factory=frozenset)
    source_type: SourceType = "text"

    def __post_init__(self) -> None:
        if not self.doc_id.strip():
            raise ValueError("doc_id must be non-empty.")
        if not self.tenant_id.strip():
            raise ValueError("tenant_id must be non-empty.")
        if self.version < 1:
            raise ValueError("version must be >= 1.")


@dataclass(slots=True)
class Chunk:
    """Indexed knowledge chunk with provenance, ACL, and citation coordinates."""

    chunk_id: str
    doc_id: str
    version: int
    tenant_id: str
    acl_roles: frozenset[str]
    title: str
    heading_path: str
    text: str
    context_prefix: str
    content_hash: str
    source_type: SourceType
    char_start: int
    char_end: int
    page_number: int | None = None
    block_index: int = 0
    tombstoned: bool = False

    @property
    def contextualized_text(self) -> str:
        """Text indexed by BM25/dense encoders after Contextual Retrieval prefix."""
        if self.context_prefix:
            return f"{self.context_prefix}\n{self.text}"
        return self.text


class StructureAwareChunker:
    """Splits Markdown/structured text while preserving headings, tables, and pages.

    Models the offline equivalent of ``docling`` ``DocumentConverter`` +
    ``HybridChunker``: headings establish ``heading_path``, markdown tables
    stay intact when within ``max_chars``, and ``[PAGE N]`` markers track
    1-indexed PDF page coordinates.
    """

    _HEADING_RE = re.compile(r"^(#{1,6})\s+(.+)$")
    _PAGE_RE = re.compile(r"^\[PAGE\s+(\d+)\]\s*$")

    def __init__(
        self,
        max_chars: int = 420,
        contextual_prefix_fn: Callable[[DocumentRecord, str, str], str] | None = None,
    ) -> None:
        if max_chars < 80:
            raise ValueError("max_chars must be >= 80.")
        self.max_chars = max_chars
        self.contextual_prefix_fn = contextual_prefix_fn

    def chunk_document(self, doc: DocumentRecord) -> list[Chunk]:
        """Parse ``doc.content`` into structure-aware chunks with exact offsets."""
        lines = doc.content.splitlines(keepends=True)
        headings: dict[int, str] = {}
        current_page: int | None = 1 if doc.source_type == "pdf" else None

        blocks: list[tuple[str, str, int, int, int | None]] = []
        buf: list[str] = []
        buf_start = 0
        buf_heading = doc.title
        buf_page = current_page
        cursor = 0

        def flush_buffer() -> None:
            if not buf:
                return
            raw = "".join(buf).strip()
            if raw:
                start = doc.content.find(raw, buf_start)
                if start < 0:
                    start = buf_start
                end = start + len(raw)
                blocks.append((buf_heading, raw, start, end, buf_page))
            buf.clear()

        for line in lines:
            stripped = line.strip()
            page_match = self._PAGE_RE.match(stripped)
            if page_match:
                flush_buffer()
                current_page = int(page_match.group(1))
                if current_page < 1:
                    raise ValueError("PDF page markers must be 1-indexed (>= 1).")
                cursor += len(line)
                buf_start = cursor
                buf_page = current_page
                continue

            heading_match = self._HEADING_RE.match(stripped)
            if heading_match:
                flush_buffer()
                level = len(heading_match.group(1))
                title = heading_match.group(2).strip()
                headings[level] = title
                for lvl in list(headings):
                    if lvl > level:
                        del headings[lvl]
                buf_heading = " > ".join(
                    headings[k] for k in sorted(headings)
                )
                cursor += len(line)
                buf_start = cursor
                buf_page = current_page
                continue

            if not stripped:
                flush_buffer()
                cursor += len(line)
                buf_start = cursor
                buf_page = current_page
                continue

            if not buf:
                buf_start = cursor
                buf_page = current_page
            buf.append(line)
            cursor += len(line)

        flush_buffer()

        # Merge small adjacent blocks under the same heading/page up to max_chars
        merged: list[tuple[str, str, int, int, int | None]] = []
        for heading, text, start, end, page in blocks:
            is_table = text.lstrip().startswith("|")
            if (
                merged
                and merged[-1][0] == heading
                and merged[-1][4] == page
                and not is_table
                and not merged[-1][1].lstrip().startswith("|")
                and len(merged[-1][1]) + 2 + len(text) <= self.max_chars
            ):
                prev_h, prev_t, prev_s, _, prev_p = merged[-1]
                merged[-1] = (prev_h, f"{prev_t}\n\n{text}", prev_s, end, prev_p)
            elif len(text) > self.max_chars and not is_table:
                # Split oversized prose paragraphs on sentence/word boundaries
                sub_offset = 0
                remaining = text
                while remaining:
                    if len(remaining) <= self.max_chars:
                        piece = remaining
                        remaining = ""
                    else:
                        cut = remaining.rfind(" ", 0, self.max_chars)
                        if cut <= 0:
                            cut = self.max_chars
                        piece = remaining[:cut].rstrip()
                        remaining = remaining[cut:].lstrip()
                    p_start = start + sub_offset
                    p_end = p_start + len(piece)
                    merged.append((heading, piece, p_start, p_end, page))
                    sub_offset = text.find(remaining, sub_offset) if remaining else len(text)
            else:
                merged.append((heading, text, start, end, page))

        chunks: list[Chunk] = []
        for idx, (heading, text, start, end, page) in enumerate(merged):
            prefix = (
                self.contextual_prefix_fn(doc, heading, text)
                if self.contextual_prefix_fn is not None
                else f"[Doc: {doc.title} | Section: {heading}]"
            )
            chunks.append(
                Chunk(
                    chunk_id=f"{doc.doc_id}:v{doc.version}:c{idx}",
                    doc_id=doc.doc_id,
                    version=doc.version,
                    tenant_id=doc.tenant_id,
                    acl_roles=doc.acl_roles,
                    title=doc.title,
                    heading_path=heading,
                    text=text,
                    context_prefix=prefix,
                    content_hash=sha256_text(text),
                    source_type=doc.source_type,
                    char_start=start,
                    char_end=end,
                    page_number=page,
                    block_index=idx,
                )
            )
        return chunks


# ---------------------------------------------------------------------------
# 2. BM25 Lexical Baseline, Deterministic Dense Vectors (MRL/Quant) & RRF
# ---------------------------------------------------------------------------


class BM25Index:
    """Okapi BM25 lexical index over active chunks."""

    def __init__(self, k1: float = 1.5, b: float = 0.75) -> None:
        self.k1 = k1
        self.b = b
        self._chunks: list[Chunk] = []
        self._doc_freqs: dict[str, int] = {}
        self._term_freqs: list[dict[str, int]] = []
        self._doc_lens: list[int] = []
        self._avg_len: float = 0.0

    def build(self, chunks: Iterable[Chunk]) -> None:
        self._chunks = [c for c in chunks if not c.tombstoned]
        self._doc_freqs.clear()
        self._term_freqs.clear()
        self._doc_lens.clear()

        for chunk in self._chunks:
            tokens = tokenize(chunk.contextualized_text)
            tf: dict[str, int] = {}
            for tok in tokens:
                tf[tok] = tf.get(tok, 0) + 1
            self._term_freqs.append(tf)
            self._doc_lens.append(len(tokens))
            for tok in tf:
                self._doc_freqs[tok] = self._doc_freqs.get(tok, 0) + 1

        n = len(self._chunks)
        self._avg_len = (sum(self._doc_lens) / n) if n else 0.0

    def score_all(
        self,
        query: str,
        predicate: Callable[[Chunk], bool] | None = None,
    ) -> list[tuple[Chunk, float]]:
        """Return ``(chunk, bm25_score)`` sorted descending."""
        q_tokens = tokenize(query)
        n = len(self._chunks)
        if not q_tokens or n == 0:
            return []

        results: list[tuple[Chunk, float]] = []
        for idx, chunk in enumerate(self._chunks):
            if chunk.tombstoned:
                continue
            if predicate is not None and not predicate(chunk):
                continue
            tf = self._term_freqs[idx]
            dl = self._doc_lens[idx]
            score = 0.0
            for term in q_tokens:
                freq = tf.get(term, 0)
                if freq == 0:
                    continue
                df = self._doc_freqs.get(term, 0)
                idf = math.log(1.0 + (n - df + 0.5) / (df + 0.5))
                denom = freq + self.k1 * (
                    1.0 - self.b + self.b * (dl / (self._avg_len or 1.0))
                )
                score += idf * (freq * (self.k1 + 1.0)) / denom
            if score > 0.0:
                results.append((chunk, score))

        results.sort(key=lambda item: (-item[1], item[0].chunk_id))
        return results


def _hash_embed(text: str, dim: int = 128) -> list[float]:
    """Deterministic unit-normalized feature-hashing vector with bigram support.

    Supports Matryoshka (MRL) prefix truncation: lower-index dimensions carry
    unigram signal and higher-index dimensions carry bigram refinement.
    """
    tokens = tokenize(text)
    vec = [0.0] * dim
    if not tokens:
        return vec

    unigram_cap = max(16, dim // 2)
    for tok in tokens:
        digest = hashlib.blake2b(tok.encode("utf-8"), digest_size=8).digest()
        bucket = int.from_bytes(digest[:4], "big") % unigram_cap
        sign = 1.0 if (digest[4] & 1) == 0 else -1.0
        vec[bucket] += sign

    for a, b in zip(tokens, tokens[1:]):
        bigram = f"{a}_{b}"
        digest = hashlib.blake2b(bigram.encode("utf-8"), digest_size=8).digest()
        bucket = unigram_cap + (int.from_bytes(digest[:4], "big") % (dim - unigram_cap))
        sign = 1.0 if (digest[4] & 1) == 0 else -1.0
        vec[bucket] += 0.7 * sign

    norm = math.sqrt(sum(v * v for v in vec))
    if norm > 0.0:
        vec = [v / norm for v in vec]
    return vec


def truncate_mrl(vec: Sequence[float], target_dim: int) -> list[float]:
    """Truncate a vector to ``target_dim`` and re-normalize (Matryoshka MRL)."""
    if target_dim < 1 or target_dim > len(vec):
        raise ValueError(f"target_dim must be in [1, {len(vec)}].")
    sliced = list(vec[:target_dim])
    norm = math.sqrt(sum(v * v for v in sliced))
    return [v / norm for v in sliced] if norm > 0.0 else sliced


def quantize_binary(vec: Sequence[float]) -> int:
    """Pack sign bits of ``vec`` into a Python int bitmask (1 bit/dim)."""
    bits = 0
    for idx, val in enumerate(vec):
        if val >= 0.0:
            bits |= 1 << idx
    return bits


def hamming_similarity(a: int, b: int, dim: int) -> float:
    """Normalized Hamming similarity in [0.0, 1.0] for binary-quantized vectors."""
    xor_bits = a ^ b
    return 1.0 - (xor_bits.bit_count() / float(dim))


def cosine_similarity(a: Sequence[float], b: Sequence[float]) -> float:
    return sum(x * y for x, y in zip(a, b))


class DeterministicDenseIndex:
    """Deterministic vector index supporting MRL truncation and binary rescoring."""

    def __init__(self, full_dim: int = 128, mrl_dim: int = 64) -> None:
        if mrl_dim > full_dim:
            raise ValueError("mrl_dim must be <= full_dim.")
        self.full_dim = full_dim
        self.mrl_dim = mrl_dim
        self._entries: list[tuple[Chunk, list[float], int]] = []

    def build(self, chunks: Iterable[Chunk]) -> None:
        self._entries.clear()
        for chunk in chunks:
            if chunk.tombstoned:
                continue
            full_vec = _hash_embed(chunk.contextualized_text, dim=self.full_dim)
            mrl_vec = truncate_mrl(full_vec, self.mrl_dim)
            b_vec = quantize_binary(mrl_vec)
            self._entries.append((chunk, mrl_vec, b_vec))

    def search(
        self,
        query: str,
        top_k: int = 10,
        predicate: Callable[[Chunk], bool] | None = None,
        use_binary_rescore: bool = True,
        rescore_factor: int = 3,
    ) -> tuple[list[tuple[Chunk, float]], int]:
        """Return ``([(chunk, cosine_score)], tuples_scanned)``."""
        q_full = _hash_embed(query, dim=self.full_dim)
        q_mrl = truncate_mrl(q_full, self.mrl_dim)
        q_bin = quantize_binary(q_mrl)

        candidates: list[tuple[Chunk, list[float], float]] = []
        scanned = 0
        for chunk, mrl_vec, b_vec in self._entries:
            if chunk.tombstoned:
                continue
            if predicate is not None and not predicate(chunk):
                continue
            scanned += 1
            coarse = (
                hamming_similarity(q_bin, b_vec, self.mrl_dim)
                if use_binary_rescore
                else cosine_similarity(q_mrl, mrl_vec)
            )
            candidates.append((chunk, mrl_vec, coarse))

        candidates.sort(key=lambda item: (-item[2], item[0].chunk_id))
        shortlist = candidates[: max(top_k, top_k * rescore_factor)]
        rescored = [
            (chunk, cosine_similarity(q_mrl, mrl_vec))
            for chunk, mrl_vec, _ in shortlist
        ]
        rescored.sort(key=lambda item: (-item[1], item[0].chunk_id))
        return rescored[:top_k], scanned


def reciprocal_rank_fusion(
    ranked_lists: Sequence[Sequence[tuple[Chunk, float]]],
    k: int = 60,
) -> list[tuple[Chunk, float]]:
    """Combine multiple ranked lists via Reciprocal Rank Fusion: ``1 / (k + rank)``."""
    scores: dict[str, float] = {}
    chunk_by_id: dict[str, Chunk] = {}
    for ranked in ranked_lists:
        for rank_idx, (chunk, _) in enumerate(ranked, start=1):
            chunk_by_id[chunk.chunk_id] = chunk
            scores[chunk.chunk_id] = scores.get(chunk.chunk_id, 0.0) + (
                1.0 / (k + rank_idx)
            )
    fused = [
        (chunk_by_id[cid], score)
        for cid, score in scores.items()
    ]
    fused.sort(key=lambda item: (-item[1], item[0].chunk_id))
    return fused


# ---------------------------------------------------------------------------
# 3. Tenant ACLs, Pre-Filter vs Post-Filter Recall Collapse, Reranker & CDC/GDPR
# ---------------------------------------------------------------------------


@dataclass(frozen=True, slots=True)
class TenantPrincipal:
    """Authenticated caller identity for multi-tenant ACL enforcement."""

    tenant_id: str
    roles: frozenset[str] = field(default_factory=frozenset)


def acl_allows(chunk: Chunk, principal: TenantPrincipal) -> bool:
    """Enforce strict tenant isolation and role intersection."""
    if chunk.tombstoned:
        return False
    if chunk.tenant_id != principal.tenant_id:
        return False
    if not chunk.acl_roles:
        return True
    return bool(chunk.acl_roles & principal.roles)


class CrossEncoderReranker:
    """Joint query-chunk reranker modeling bi-encoder -> cross-encoder stage 2."""

    def rerank(
        self,
        query: str,
        candidates: Sequence[tuple[Chunk, float]],
        top_n: int = 5,
    ) -> list[tuple[Chunk, float]]:
        q_tokens = tokenize(query)
        q_set = set(q_tokens)
        q_bigrams = set(zip(q_tokens, q_tokens[1:]))

        scored: list[tuple[Chunk, float]] = []
        for chunk, rrf_score in candidates:
            c_tokens = tokenize(chunk.text)
            c_set = set(c_tokens)
            c_bigrams = set(zip(c_tokens, c_tokens[1:]))
            h_set = set(tokenize(chunk.heading_path))

            coverage = len(q_set & c_set) / float(len(q_set) or 1)
            bigram_bonus = (
                len(q_bigrams & c_bigrams) / float(len(q_bigrams) or 1)
                if q_bigrams
                else 0.0
            )
            heading_bonus = len(q_set & h_set) / float(len(q_set) or 1)
            joint_score = (
                0.55 * coverage
                + 0.20 * bigram_bonus
                + 0.15 * heading_bonus
                + 0.10 * min(1.0, rrf_score * 30.0)
            )
            scored.append((chunk, round(joint_score, 6)))

        scored.sort(key=lambda item: (-item[1], item[0].chunk_id))
        return scored[:top_n]


@dataclass(frozen=True, slots=True)
class TombstoneRecord:
    """Audit record for GDPR deletion and compaction."""

    doc_id: str
    tenant_id: str
    deleted_at: str
    reason: str
    chunks_tombstoned: int


@dataclass(frozen=True, slots=True)
class UpsertReport:
    """Result of CDC incremental document ingestion."""

    doc_id: str
    action: Literal["inserted", "updated", "skipped_stale_version"]
    chunks_added: int
    chunks_deduplicated: int
    chunks_superseded: int


@dataclass(frozen=True, slots=True)
class RetrievalResult:
    """Structured output from pre-filter or post-filter retrieval."""

    strategy: Literal["pre_filter_hybrid", "post_filter_hybrid"]
    chunks: list[tuple[Chunk, float]]
    raw_candidates_before_acl: int
    authorized_count: int
    recall_collapsed: bool


class KnowledgeBase:
    """Tenant-aware P2 Knowledge Base with CDC sync, GDPR tombstones, and hybrid search."""

    def __init__(self, chunker: StructureAwareChunker | None = None) -> None:
        self.chunker = chunker or StructureAwareChunker()
        self._chunks: list[Chunk] = []
        self._doc_versions: dict[tuple[str, str], int] = {}
        self._active_hashes: dict[tuple[str, str], set[str]] = {}
        self._tombstones: list[TombstoneRecord] = []
        self.bm25 = BM25Index()
        self.dense = DeterministicDenseIndex()
        self.reranker = CrossEncoderReranker()
        self._dirty = False

    def upsert_document(self, doc: DocumentRecord) -> UpsertReport:
        """CDC incremental upsert: ignores stale versions, supersedes old chunks, deduplicates."""
        key = (doc.tenant_id, doc.doc_id)
        prev_version = self._doc_versions.get(key, 0)
        if doc.version <= prev_version:
            return UpsertReport(
                doc_id=doc.doc_id,
                action="skipped_stale_version",
                chunks_added=0,
                chunks_deduplicated=0,
                chunks_superseded=0,
            )

        superseded = 0
        for chunk in self._chunks:
            if (
                chunk.tenant_id == doc.tenant_id
                and chunk.doc_id == doc.doc_id
                and not chunk.tombstoned
            ):
                chunk.tombstoned = True
                superseded += 1

        # Reset active hash set for this doc before adding new version chunks
        seen_hashes: set[str] = set()
        candidate_chunks = self.chunker.chunk_document(doc)
        added = 0
        deduped = 0
        for chunk in candidate_chunks:
            if chunk.content_hash in seen_hashes:
                deduped += 1
                continue
            seen_hashes.add(chunk.content_hash)
            self._chunks.append(chunk)
            added += 1

        self._doc_versions[key] = doc.version
        self._active_hashes[key] = seen_hashes
        self._dirty = True
        return UpsertReport(
            doc_id=doc.doc_id,
            action="updated" if prev_version > 0 else "inserted",
            chunks_added=added,
            chunks_deduplicated=deduped,
            chunks_superseded=superseded,
        )

    def gdpr_delete(
        self,
        tenant_id: str,
        doc_id: str,
        reason: str = "gdpr_erasure_request",
        now: datetime | None = None,
    ) -> TombstoneRecord:
        """Immediately tombstone all chunks for ``(tenant_id, doc_id)``."""
        count = 0
        for chunk in self._chunks:
            if (
                chunk.tenant_id == tenant_id
                and chunk.doc_id == doc_id
                and not chunk.tombstoned
            ):
                chunk.tombstoned = True
                count += 1
        self._active_hashes.pop((tenant_id, doc_id), None)
        ts = (now or datetime.now(timezone.utc)).isoformat()
        record = TombstoneRecord(
            doc_id=doc_id,
            tenant_id=tenant_id,
            deleted_at=ts,
            reason=reason,
            chunks_tombstoned=count,
        )
        self._tombstones.append(record)
        self._dirty = True
        return record

    def compact_tombstones(self) -> int:
        """Physically purge tombstoned chunks from storage and rebuild indexes."""
        before = len(self._chunks)
        self._chunks = [c for c in self._chunks if not c.tombstoned]
        purged = before - len(self._chunks)
        self._dirty = True
        self._ensure_indexes()
        return purged

    @property
    def active_chunks(self) -> list[Chunk]:
        return [c for c in self._chunks if not c.tombstoned]

    @property
    def tombstones(self) -> list[TombstoneRecord]:
        return list(self._tombstones)

    def _ensure_indexes(self) -> None:
        if self._dirty:
            active = self.active_chunks
            self.bm25.build(active)
            self.dense.build(active)
            self._dirty = False

    def retrieve_pre_filter(
        self,
        query: str,
        principal: TenantPrincipal,
        top_k: int = 5,
        candidate_k: int = 15,
        rerank: bool = True,
    ) -> RetrievalResult:
        """Filter-before-retrieval (ACORN-1 / pgvector iterative_scan model)."""
        self._ensure_indexes()
        pred = lambda c: acl_allows(c, principal)
        bm25_hits = self.bm25.score_all(query, predicate=pred)[:candidate_k]
        dense_hits, _ = self.dense.search(query, top_k=candidate_k, predicate=pred)
        fused = reciprocal_rank_fusion([bm25_hits, dense_hits], k=60)
        final = (
            self.reranker.rerank(query, fused[:candidate_k], top_n=top_k)
            if rerank
            else fused[:top_k]
        )
        return RetrievalResult(
            strategy="pre_filter_hybrid",
            chunks=final,
            raw_candidates_before_acl=len(fused),
            authorized_count=len(final),
            recall_collapsed=False,
        )

    def retrieve_post_filter(
        self,
        query: str,
        principal: TenantPrincipal,
        top_k: int = 5,
        rerank: bool = True,
    ) -> RetrievalResult:
        """Anti-pattern: global top-k before ACL check, demonstrating recall collapse."""
        self._ensure_indexes()
        bm25_global = self.bm25.score_all(query)[:top_k]
        dense_global, _ = self.dense.search(query, top_k=top_k)
        fused_global = reciprocal_rank_fusion([bm25_global, dense_global], k=60)[:top_k]
        authorized = [
            (chunk, score)
            for chunk, score in fused_global
            if acl_allows(chunk, principal)
        ]
        final = (
            self.reranker.rerank(query, authorized, top_n=top_k)
            if rerank and authorized
            else authorized[:top_k]
        )
        return RetrievalResult(
            strategy="post_filter_hybrid",
            chunks=final,
            raw_candidates_before_acl=len(fused_global),
            authorized_count=len(final),
            recall_collapsed=len(final) < min(top_k, len(fused_global)),
        )


# ---------------------------------------------------------------------------
# 4. IR Evaluation Metrics (Recall@K, Precision@K, MRR, nDCG@K)
# ---------------------------------------------------------------------------


def recall_at_k(retrieved_ids: Sequence[str], relevant_ids: set[str], k: int) -> float:
    if not relevant_ids or k <= 0:
        return 0.0
    hits = sum(1 for cid in retrieved_ids[:k] if cid in relevant_ids)
    return hits / float(len(relevant_ids))


def precision_at_k(retrieved_ids: Sequence[str], relevant_ids: set[str], k: int) -> float:
    if k <= 0:
        return 0.0
    top = retrieved_ids[:k]
    if not top:
        return 0.0
    hits = sum(1 for cid in top if cid in relevant_ids)
    return hits / float(k)


def mean_reciprocal_rank(
    runs: dict[str, list[str]],
    qrels: dict[str, set[str]],
) -> float:
    if not qrels:
        return 0.0
    total = 0.0
    for qid, rel in qrels.items():
        ranked = runs.get(qid, [])
        rr = 0.0
        for idx, cid in enumerate(ranked, start=1):
            if cid in rel:
                rr = 1.0 / idx
                break
        total += rr
    return total / float(len(qrels))


def ndcg_at_k(retrieved_ids: Sequence[str], relevant_ids: set[str], k: int) -> float:
    if not relevant_ids or k <= 0:
        return 0.0
    dcg = 0.0
    for idx, cid in enumerate(retrieved_ids[:k], start=1):
        if cid in relevant_ids:
            dcg += 1.0 / math.log2(idx + 1)
    ideal_hits = min(k, len(relevant_ids))
    idcg = sum(1.0 / math.log2(idx + 1) for idx in range(1, ideal_hits + 1))
    return (dcg / idcg) if idcg > 0.0 else 0.0


def evaluate_retrieval(
    runs: dict[str, list[str]],
    qrels: dict[str, set[str]],
    k: int = 5,
) -> dict[str, float]:
    """Compute macro-averaged Recall@K, Precision@K, MRR, and nDCG@K."""
    if not qrels:
        return {f"recall@{k}": 0.0, f"precision@{k}": 0.0, "mrr": 0.0, f"ndcg@{k}": 0.0}
    recalls = [recall_at_k(runs.get(q, []), rel, k) for q, rel in qrels.items()]
    precisions = [precision_at_k(runs.get(q, []), rel, k) for q, rel in qrels.items()]
    ndcgs = [ndcg_at_k(runs.get(q, []), rel, k) for q, rel in qrels.items()]
    n = float(len(qrels))
    return {
        f"recall@{k}": round(sum(recalls) / n, 4),
        f"precision@{k}": round(sum(precisions) / n, 4),
        "mrr": round(mean_reciprocal_rank(runs, qrels), 4),
        f"ndcg@{k}": round(sum(ndcgs) / n, 4),
    }


# ---------------------------------------------------------------------------
# 5. Citations API Index Validation & Grounded Abstention Formatter
# ---------------------------------------------------------------------------


@dataclass(frozen=True, slots=True)
class CitationSpan:
    """Validated Anthropic Citations API span (SRC-015)."""

    location_type: CitationLocationType
    document_index: int
    document_title: str
    cited_text: str
    start_char_index: int | None = None
    end_char_index: int | None = None
    start_page_number: int | None = None
    end_page_number: int | None = None
    start_block_index: int | None = None
    end_block_index: int | None = None

    def __post_init__(self) -> None:
        if self.document_index < 0:
            raise ValueError("document_index must be 0-indexed (>= 0).")
        if self.location_type == "char_location":
            if (
                self.start_char_index is None
                or self.end_char_index is None
                or self.start_char_index < 0
                or self.end_char_index <= self.start_char_index
            ):
                raise ValueError(
                    "char_location requires 0-indexed start_char_index >= 0 and "
                    "exclusive end_char_index > start_char_index."
                )
        elif self.location_type == "page_location":
            if (
                self.start_page_number is None
                or self.end_page_number is None
                or self.start_page_number < 1
                or self.end_page_number < self.start_page_number
            ):
                raise ValueError(
                    "page_location requires 1-indexed start_page_number >= 1 and "
                    "end_page_number >= start_page_number."
                )
        elif self.location_type == "content_block_location":
            if (
                self.start_block_index is None
                or self.end_block_index is None
                or self.start_block_index < 0
                or self.end_block_index < self.start_block_index
            ):
                raise ValueError(
                    "content_block_location requires 0-indexed start_block_index >= 0 "
                    "and end_block_index >= start_block_index."
                )


@dataclass(frozen=True, slots=True)
class GroundedResponse:
    """Answer grounded in validated citations or explicit abstention."""

    answer: str
    citations: list[CitationSpan]
    abstained: bool
    abstention_reason: str | None = None


def validate_citations_request_compatibility(
    citations_enabled: bool,
    output_config_format: dict[str, Any] | None,
) -> None:
    """Guard against Anthropic 400 error: citations + output_config.format (SRC-015)."""
    if citations_enabled and output_config_format is not None:
        raise ValueError(
            "400 Bad Request guard: citations={'enabled': True} cannot be "
            "combined with output_config.format in the same request (SRC-015). "
            "Use tool use or a two-step cite-then-structure pipeline."
        )


class GroundedCitationFormatter:
    """Formats retrieved evidence into grounded citations or explicit abstention."""

    def __init__(self, min_rerank_score: float = 0.25) -> None:
        self.min_rerank_score = min_rerank_score

    def format_response(
        self,
        query: str,
        ranked_chunks: Sequence[tuple[Chunk, float]],
    ) -> GroundedResponse:
        supporting = [
            (chunk, score)
            for chunk, score in ranked_chunks
            if score >= self.min_rerank_score
        ]
        if not supporting:
            return GroundedResponse(
                answer=(
                    f"Insufficient authorized evidence to answer: '{query}'. "
                    "Abstaining rather than speculating."
                ),
                citations=[],
                abstained=True,
                abstention_reason="no_authorized_evidence_above_threshold",
            )

        citations: list[CitationSpan] = []
        snippets: list[str] = []
        for doc_idx, (chunk, _) in enumerate(supporting[:3]):
            if chunk.source_type == "pdf" and chunk.page_number is not None:
                span = CitationSpan(
                    location_type="page_location",
                    document_index=doc_idx,
                    document_title=chunk.title,
                    cited_text=chunk.text,
                    start_page_number=chunk.page_number,
                    end_page_number=chunk.page_number,
                )
                loc_label = f"p.{chunk.page_number}"
            elif chunk.source_type == "custom":
                span = CitationSpan(
                    location_type="content_block_location",
                    document_index=doc_idx,
                    document_title=chunk.title,
                    cited_text=chunk.text,
                    start_block_index=chunk.block_index,
                    end_block_index=chunk.block_index,
                )
                loc_label = f"block {chunk.block_index}"
            else:
                span = CitationSpan(
                    location_type="char_location",
                    document_index=doc_idx,
                    document_title=chunk.title,
                    cited_text=chunk.text,
                    start_char_index=chunk.char_start,
                    end_char_index=chunk.char_end,
                )
                loc_label = f"chars {chunk.char_start}:{chunk.char_end}"
            citations.append(span)
            snippets.append(f"[{doc_idx}] ({chunk.title}, {loc_label}): {chunk.text}")

        return GroundedResponse(
            answer="Grounded findings:\n" + "\n".join(snippets),
            citations=citations,
            abstained=False,
            abstention_reason=None,
        )


def optional_sdk_status() -> dict[str, bool]:
    """Lazily probe optional live SDKs without importing them at module load."""
    status: dict[str, bool] = {}
    for pkg in ("anthropic", "docling", "qdrant_client", "pgvector", "ranx", "ragas"):
        try:
            __import__(pkg)
            status[pkg] = True
        except ImportError:
            status[pkg] = False
    return status


# ---------------------------------------------------------------------------
# 6. P2 Insurance Claims AI Offline Walkthrough
# ---------------------------------------------------------------------------


def _run_demo() -> None:
    kb = KnowledgeBase(chunker=StructureAwareChunker(max_chars=260))

    # Populate 8 noise documents for tenant_beta + 1 target policy for tenant_alpha
    for i in range(8):
        kb.upsert_document(
            DocumentRecord(
                doc_id=f"beta-windshield-{i}",
                tenant_id="tenant_beta",
                title="OEM Windshield Replacement Deductible",
                content=(
                    "# OEM Windshield Replacement Deductible\n"
                    "OEM windshield replacement deductible is $500 for commercial fleets."
                ),
                version=1,
                acl_roles=frozenset({"adjuster"}),
            )
        )

    alpha_report = kb.upsert_document(
        DocumentRecord(
            doc_id="alpha-glass-policy",
            tenant_id="tenant_alpha",
            title="Alpha Personal Auto Glass Endorsement",
            source_type="pdf",
            acl_roles=frozenset({"adjuster"}),
            version=1,
            content=(
                "[PAGE 1]\n"
                "# Windshield & Glass Coverage\n"
                "OEM windshield replacement carries a $250 deductible after calibration.\n\n"
                "[PAGE 2]\n"
                "# Exclusions\n"
                "Racing track damage and intentional acts are excluded."
            ),
        )
    )
    print(
        f"Ingested {alpha_report.doc_id}: action={alpha_report.action}, "
        f"chunks={alpha_report.chunks_added}"
    )

    principal = TenantPrincipal(tenant_id="tenant_alpha", roles=frozenset({"adjuster"}))
    query = "OEM windshield replacement deductible"

    post_res = kb.retrieve_post_filter(query, principal, top_k=3)
    pre_res = kb.retrieve_pre_filter(query, principal, top_k=3)
    print(
        f"Post-filter authorized={post_res.authorized_count}/3 "
        f"(recall_collapsed={post_res.recall_collapsed})"
    )
    print(
        f"Pre-filter authorized={pre_res.authorized_count} "
        f"(recall_collapsed={pre_res.recall_collapsed})"
    )

    formatter = GroundedCitationFormatter(min_rerank_score=0.25)
    grounded = formatter.format_response(query, pre_res.chunks)
    first_span = grounded.citations[0]
    print(
        f"Grounded abstained={grounded.abstained}, "
        f"citation_type={first_span.location_type}, page={first_span.start_page_number}"
    )

    tomb = kb.gdpr_delete(tenant_id="tenant_alpha", doc_id="alpha-glass-policy")
    purged = kb.compact_tombstones()
    after_gdpr = kb.retrieve_pre_filter(query, principal, top_k=3)
    abstained_res = formatter.format_response(query, after_gdpr.chunks)
    print(
        f"GDPR deleted chunks={tomb.chunks_tombstoned}, purged={purged}, "
        f"post_delete_abstained={abstained_res.abstained}"
    )


if __name__ == "__main__":
    _run_demo()
