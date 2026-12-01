# M04 — RAG & Knowledge Systems

- **Module ID:** `M04`
- **Tier:** `Core`
- **Prerequisites:** `M00` ([Prerequisite Bridge](../00-LEARNING-GUIDE/Prerequisite-Bridge/README.md), [Prerequisite Map](../00-LEARNING-GUIDE/Prerequisite-Map.md)), `M01` ([LLM Foundations](../01-LLM-FOUNDATIONS/README.md)), `M03` ([Context Engineering](../03-CONTEXT-ENGINEERING/README.md))
- **Canonical Ownership Scope:** Ingestion lifecycle (`docling`), structure-aware chunking (`HybridChunker`), BM25 baseline + RRF fusion, filterable HNSW (`pgvector` `iterative_scan`, `qdrant` `Prefetch` + `AcornSearchParams`, ACORN-1), tenant ACLs, CDC sync + GDPR tombstones, Contextual Retrieval vs. Late Chunking, Citations API, and GraphRAG vs. LazyGraphRAG.
- **Default Stack:** Python 3.12+ (`anthropic>=2.14.0,<3`, `docling>=2.154.0,<3`, `pgvector>=0.4.0,<0.6` [PyPI `0.5.1` / Postgres `0.8.7`], `qdrant-client>=1.17.0,<2` [latest `1.20.0`], `ranx>=0.3.21`, `ragas>=0.4.0,<0.5` [latest `0.4.4`], stdlib `unittest`, `dataclasses`, `hashlib`, `re`, `datetime`)
- **Source Ledger IDs:** `SRC-009`, `SRC-013`, `SRC-014`, `SRC-015`, `SRC-038`, `SRC-039`, `SRC-040`, `SRC-041`, `SRC-042`, `SRC-043`, `SRC-044`, `SRC-045`, `SRC-076`, `SRC-078`
- **Last Verified Date:** `2026-11-30`

---

## 1. Overview and motivation

### Why this matters
In production enterprise AI—such as our **Insurance Claims AI (`P2` Tenant-Aware Knowledge Assistant)**—the facts required to answer a claim adjuster's question live across thousands of multi-tenant policy PDFs, endorsements, deductible tables, and claims bulletins that change weekly. Dumping everything into a long context window fails on cost, latency, and attention dilution ([M03 Context Engineering](../03-CONTEXT-ENGINEERING/README.md)), while naive "chunk at 500 characters + vector search + stuff top-5 into a prompt" fails in four predictable ways:

1. **Broken document structure & stale duplicates:** Naive fixed-character splitting slices markdown/PDF tables in half and strips section headings, while missing Change Data Capture (CDC) versioning and General Data Protection Regulation (GDPR) tombstones serves superseded deductibles or erased claimant records.
2. **Lexical blind spots on exact identifiers:** Dense embeddings alone routinely miss exact policy codes (`POL-8841-GLASS`), endorsement numbers, or rare exclusions unless paired with a **Best Matching 25 (BM25) lexical baseline** and **Reciprocal Rank Fusion (RRF)**.
3. **HNSW overfiltering & tenant ACL recall collapse:** Applying tenant or role Access Control List (ACL) filters *after* a Hierarchical Navigable Small World (HNSW) vector search (`post-filtering`) collapses recall to zero when a tenant owns a small fraction of the corpus, or leaks unauthorized records if implemented carelessly.
4. **Ungrounded answers & Citations API `400` errors:** Without strict citation coordinate validation (`0-indexed` character/block vs. `1-indexed` PDF page), explicit abstention when evidence is missing, and awareness that `citations={"enabled": True}` cannot be combined with `output_config.format`, systems either hallucinate coverage or crash in production.

This module teaches you how to build, evaluate, and troubleshoot a **tenant-aware hybrid Retrieval-Augmented Generation (RAG) pipeline** in Python 3.12+ via [rag_pipeline.py](./rag_pipeline.py). Next, we lock down the exact learning outcomes you will be able to demonstrate by the end of the module.

### Prerequisites
- **Completed `M00`, `M01`, and `M03`:** Tokenization and latency mechanics ([M01 LLM Foundations](../01-LLM-FOUNDATIONS/README.md)); attention budgets and prompt-caching prefix economics ([M03 Context Engineering](../03-CONTEXT-ENGINEERING/README.md)).
- **Explicit Scope Boundaries (Deferred to Downstream Modules):**
  - Prompt caching mechanics & prefix floors -> [M03 Context Engineering](../03-CONTEXT-ENGINEERING/README.md) (M04 applies caching specifically to Contextual Retrieval).
  - MCP tool servers & API streaming -> [M05 Tools, API & MCP](../05-TOOLS-API-AND-MCP/README.md).
  - Full RAG Triad / `ragas` CI release gates & judge calibration -> [M07 Evaluation Engineering](../07-EVALUATION-ENGINEERING/README.md) (M04 covers Information Retrieval (IR) metrics `Recall@K`/`Precision@K`/Mean Reciprocal Rank (`MRR`)/Normalized Discounted Cumulative Gain at rank `K` (`nDCG@K`), `ranx`, and grounded answer metrics).
  - Full Attribute-Based Access Control (ABAC)/threat modeling & prompt-injection defense -> [M08 AI Security & Governance](../08-AI-SECURITY-AND-GOVERNANCE/README.md).
  - Matryoshka Representation Learning (MRL)/quantization serving TCO & capacity planning -> [M10 Cost, Latency & Scale](../10-COST-LATENCY-AND-SCALE/README.md).
  - Vision `28x28` patches & PDF page limits -> [M13 Multimodal AI](../13-MULTIMODAL-AI/README.md).

---

## 2. Learning objectives

By the end of this module, you can:
1. **Explain** the end-to-end RAG ingestion, hybrid retrieval, reranking, and grounded citation lifecycle, including why BM25 + dense RRF outperforms dense-only search on exact domain identifiers.
2. **Compare** Contextual Retrieval vs. Late Chunking, `pgvector` `iterative_scan` vs. Qdrant `Prefetch` + ACORN-1, and Full GraphRAG vs. LazyGraphRAG under cost, latency, and accuracy constraints.
3. **Implement** a Python 3.12+ tenant-aware RAG pipeline ([rag_pipeline.py](./rag_pipeline.py)) with structure-aware chunking, SHA-256 deduplication, CDC versioning, GDPR tombstones, BM25 + MRL/binary-quantized dense search + RRF, cross-encoder reranking, and citation/abstention formatting.
4. **Evaluate** retrieval quality using `Recall@K`, `Precision@K`, `MRR`, and `nDCG@K` (`ranx`) and grounded generation using `ragas`.
5. **Troubleshoot** HNSW post-filter recall collapse, `400 Bad Request` errors from combining `citations` with `output_config.format`, off-by-one PDF/char citation coordinates, and GDPR erasure leakage.
6. **Design & Justify** a multi-tenant knowledge architecture (`P2`) with explicit SLA, compliance, and cloud/vector-store parity trade-offs.

Before diving into Python code and vector-index internals, let us anchor these six capabilities in a simple physical mental model of how a multi-tenant retrieval system works.

---

## 3. Plain-language mental model

Think of a production RAG system as a **locked multi-tenant evidence vault** run by three specialists:

1. **The Archivist (Ingestion & Structure-Aware Chunking):** Before filing a new policy PDF, the archivist preserves section headings and tables intact, stamps each folder with its document version and SHA-256 hash (skipping duplicates), writes a one-line context header on each page (*Contextual Retrieval*), and shreds erased claimant files immediately (*GDPR tombstones*).
2. **The Badge Gate + Dual Indexers (Pre-Filter Hybrid Retrieval):** When an adjuster asks *"What is the OEM windshield deductible under POL-8841?"*, the security gate checks the adjuster's **tenant and role badge first**—before pulling any folders. Inside that authorized slice, two indexers work in parallel: an exact **call-number ledger (`BM25`)** for `POL-8841` and a **conceptual card catalog (dense vectors)** for *"windshield deductible"*, merging their shortlists via **Reciprocal Rank Fusion (`RRF`)**.
3. **The Senior Clerk & Receipt Stamp (Reranker + Citations + Abstention):** A senior clerk (*cross-encoder reranker*) reads the top candidates word-for-word against the question and promotes the best evidence. The assistant then answers **only** from those folders, stamping exact page or character receipts (*Citations API*)—or explicitly stating *"Insufficient authorized evidence"* (*abstention*) when nothing qualifies.

> **Where the analogy breaks:** In a physical vault, you can separate tenants into physically locked rooms effortlessly. In an HNSW vector graph, records from all tenants are tangled into the same navigation graph: if you traverse the graph first and filter badges afterward (*post-filtering*), the search can exhaust its candidate budget on other tenants' nodes and return zero results for your tenant.

With that vault mental model in place, let us unpack each stage of the pipeline—starting from how raw PDFs are parsed, versioned, and erased without leaking stale or deleted data.

---

## 4. Concepts and mechanics

### 4.1 Ingestion Lifecycle, Layout-Aware Parsing, CDC Sync & GDPR Tombstones
Production documents (PDFs, DOCX, HTML) contain multi-column layouts, nested headings, and tables. Splitting raw extracted text at fixed character counts destroys table headers and mixes unrelated sections:
- **Layout-aware parsing (`docling`):** Uses `DocumentConverter` to reconstruct reading order, headings, and tables, followed by `HybridChunker` (`docling-core[chunking]`) to align chunks to document structure and tokenizer limits rather than arbitrary character boundaries.
- **Deduplication & CDC Document Versioning:** Compute a content hash (e.g., SHA-256 over normalized chunk text) to drop duplicate boilerplate chunks. Track `(tenant_id, doc_id, version)` from Change Data Capture (CDC) streams: ignore stale events (`version <= current_version`), supersede older version chunks atomically when `version > current_version`, and rebuild/update indexes incrementally.
- **GDPR Deletion & Tombstone Compaction:** Deleting a vector/chunk asynchronously in an HNSW graph is slow and error-prone. Production pipelines mark deleted `(tenant_id, doc_id)` chunks with an immediate **tombstone** (`tombstoned=True`) filtered out at query time, log an auditable `TombstoneRecord`, and physically purge tombstoned rows during scheduled **compaction** (`compact_tombstones()`).

```mermaid
---
config:
  htmlLabels: false
  fontFamily: "Arial, sans-serif"
---
stateDiagram-v2
    [*] --> Active : "Ingest or CDC upsert"
    Active --> Active : "CDC version > current\n(supersede old chunks)"
    Active --> Tombstoned : "gdpr_delete() sets\ntombstoned=True"
    Tombstoned --> Compacted : "compact_tombstones()\nphysical purge"
    Compacted --> [*]
```

*(Sources: `SRC-038`; see Section 8 for pinned `docling` version.)*

### 4.2 Contextual Retrieval vs. Late Chunking
When a chunk is isolated from its parent document (e.g., *"The deductible is $250 after calibration"* without naming the policy or vehicle type), both BM25 and dense encoders lose critical context. Two complementary techniques solve this:

1. **Contextual Retrieval:** Before indexing, an LLM generates a short `50`–`100` token situational prefix for each chunk (explaining what document and section the chunk belongs to) and prepends it before embedding and BM25 indexing.
   - **Verified impact:** Contextual Embeddings + Contextual BM25 reduces top-20 retrieval failures by **49%**, and adding reranking reduces retrieval failures by **67%**.
   - **Economics:** Because the full parent document sits in the static prefix across all chunks of that document, **prompt caching** ([M03 Context Engineering](../03-CONTEXT-ENGINEERING/README.md)) cuts the contextualization input cost by up to **90%**.
2. **Late Chunking:** Instead of calling an LLM per chunk, Late Chunking passes the **entire document** through a long-context embedding model's transformer layers *first*—allowing token embeddings in chunk 5 to attend to entity names in chunk 1—and applies mean pooling over each chunk's token span *after* full-document attention.
   - **Trade-off:** Zero per-chunk LLM calls (fast, cheap), but requires a long-context embedding model that fits the whole document and does not enrich lexical BM25 terms the way Contextual Retrieval's text prefix does.

```mermaid
---
config:
  htmlLabels: false
  fontFamily: "Arial, sans-serif"
  flowchart:
    padding: 16
---
flowchart TD
    subgraph CR["Contextual Retrieval (LLM Prefix)"]
        D1["Full Policy Document"] --> C1["Split into Chunks"]
        D1 --> PC["Cached Parent Prefix"]
        PC --> LLM["LLM Generates Prefix\n(50-100 tokens)"]
        C1 --> MERGE["Prepend Prefix\nto Chunk Text"]
        LLM --> MERGE
        MERGE --> IDX1["Index in BM25 +\nDense Vectors"]
    end
    subgraph LC["Late Chunking (Full-Doc Attention)"]
        D2["Full Policy Document"] --> ENC["Long-Context Embedder\n(Token Embeddings)"]
        ENC --> POOL["Mean Pool per\nChunk Token Span"]
        POOL --> IDX2["Index in Dense\nVectors Only"]
    end
```

*(Sources: `SRC-009`, `SRC-014`, `SRC-039`.)*

### 4.3 Hybrid Search, Quantization, Reranking & Filterable HNSW
1. **Always start with a BM25 lexical baseline:** Okapi BM25 scores exact term frequency, inverse document frequency, and length normalization. Establish BM25 metrics *before* adding dense vectors—if dense retrieval cannot beat BM25 on your evaluation set, fix chunking/data quality first.
2. **Matryoshka Representation Learning (MRL) & Quantization:** Standard embedding models spread meaning evenly across all dimensions (for example, `1,536` floats), so slicing off the tail destroys search quality. MRL trains the embedding model with nested loss functions—like Russian nesting dolls—so the strongest semantic signal is concentrated in the leading dimensions (`64` or `256` floats), allowing fast coarse retrieval on truncated vectors followed by **rescoring** top candidates with full-precision vectors (or 32x-smaller 1-bit binary-quantized vectors).
   - **Embedding model selection trade-offs:** Choose a **general-purpose dense model** (e.g., `768`–`1536` dims) for standard short-chunk semantic search; choose an **MRL-capable model** when vector RAM or latency requires dimension truncation; choose a **long-context embedding model** (`8K+` tokens) when using Late Chunking; and always pair dense embeddings with **BM25/sparse vectors** when exact policy IDs or SKUs matter.
3. **Reciprocal Rank Fusion (`RRF`):** Merges incompatible score scales (BM25 unbounded floats vs. cosine `[-1, 1]`) using rank positions alone:
   $$\text{RRF}(d) = \sum_{r \in \text{retrievers}} \frac{1}{k + \text{rank}_r(d)}$$
   with smoothing constant typically $k = 60$.
4. **Bi-Encoder Retrieve -> Cross-Encoder Rerank:** Bi-encoders embed query and chunk independently (fast `O(1)` lookup, no cross-attention). A **cross-encoder reranker** encodes `[query; chunk]` jointly with full cross-attention over the top `k` RRF candidates (`e.g., 20–50`) and returns the top `n` (`e.g., 3–5`).
5. **HNSW Overfiltering & Tenant ACLs:**
   An HNSW index is a multi-layer proximity graph where search hops greedily from node to nearest neighbor; when a selective tenant filter is applied *after* the graph search (`post-filtering`), the top-`k` slots fill up with majority-tenant neighbors and get discarded, collapsing recall to zero. Even checking the filter *during* naive graph traversal can hit dead ends where none of a node's immediate neighbors match the tenant, which is why `pgvector` `iterative_scan` and Qdrant **ACORN-1** (a predicate-aware HNSW graph traversal algorithm) are required to keep exploring past filtered-out nodes.

```text
Post-filter (BROKEN):  HNSW top-k global ─▶ apply tenant_id/ACL ─▶ 0 results (recall collapse)
Pre-filter / Iterative: apply tenant_id/ACL ─▶ HNSW iterative_scan / ACORN-1 ─▶ full top-k
```

   - **`pgvector` iterative index scans:** Enable iterative index scans so HNSW continues traversing past filtered-out tuples instead of returning fewer than `LIMIT k` rows:
     - `SET hnsw.iterative_scan = 'relaxed_order';` (or `'strict_order'` when exact distance order is required)
     - `SET hnsw.max_scan_tuples = 20000;` (default `20000`, caps worst-case scan latency).
   - **`qdrant-client` filter-aware hybrid search:** Combines hybrid `Prefetch` + `FusionQuery(fusion=Fusion.RRF)` with **ACORN-1** filter-aware HNSW traversal via `SearchParams(acorn=AcornSearchParams(enable=True, max_selectivity=0.4))`.

#### Worked RRF & Tenant-Filter Trace (`k = 60`, Query: `"POL-8841 windshield deductible"`, Caller: `tenant_alpha`)

| Chunk ID | Tenant | BM25 Rank | Dense Rank | RRF Score (`1/(60+r_bm25) + 1/(60+r_dense)`) | Post-Filter (`top-2` global) | Pre-Filter / Iterative Scan |
|---|---|---|---|---|---|---|
| `beta_auto_1` | `tenant_beta` | `#1` | `#2` | `1/61 + 1/62 = 0.0325` | Dropped by ACL (wasted slot) | Excluded before scoring |
| `beta_auto_2` | `tenant_beta` | `#2` | `#1` | `1/62 + 1/61 = 0.0325` | Dropped by ACL (wasted slot) | Excluded before scoring |
| `alpha_glass_1` | `tenant_alpha` | `#3` | `#3` | `1/63 + 1/63 = 0.0317` | **Missed (`0` results returned!)** | **Returned `#1` (`0.0317`)** |

*(Sources: `SRC-040`–`SRC-043`; see Section 8 for pinned `pgvector`/`qdrant-client` versions and `CVE-2026-3172` details.)*

### 4.4 Citations API & Grounded Abstention
Anthropic's **Citations API** attaches verifiable source spans when `"citations": {"enabled": True}` is set on document content blocks:
- **Exact Coordinate Systems:**
  - Plain text (`char_location`): **`0-indexed`**, with `end_char_index` **exclusive**.
  - PDF (`page_location`): **`1-indexed`** (`start_page_number >= 1`).
  - Custom content (`content_block_location`): **`0-indexed`** block indices.
  - `document_index`: **`0-indexed`** position in the request's document array.
- **Hard API Incompatibility:** Combining `citations={"enabled": True}` with `output_config.format` (structured JSON outputs) returns **`400 Bad Request`**. Use either **tool use** or a **two-step pipeline** (step 1: generate grounded answer with citations; step 2: parse into structured JSON).
- **Explicit Abstention:** When no authorized chunk exceeds the relevance/rerank threshold or evidence conflicts, instruct and enforce programmatic abstention (`abstained=True`) rather than guessing.

*(Source: `SRC-015`.)*

### 4.5 IR Metrics, `ragas`, and Full GraphRAG vs. LazyGraphRAG
- **IR Retrieval Metrics (`ranx`):**
  - `Recall@K`: fraction of all relevant chunks retrieved in top `K`.
  - `Precision@K`: fraction of top `K` retrieved chunks that are relevant.
  - `MRR` (Mean Reciprocal Rank): average `1 / rank_of_first_relevant_chunk`.
  - `nDCG@K`: position-discounted gain normalized against ideal ranking.
- **Grounded Answer Evaluation (`ragas`):** Uses the `ragas.metrics.collections` API paired with `llm_factory` and async `await metric.ascore(...)` returning `.value` (see [M07 Evaluation Engineering](../07-EVALUATION-ENGINEERING/README.md) for full CI gate calibration).
- **Full GraphRAG vs. LazyGraphRAG:**
  - **Full GraphRAG:** Precomputes LLM-extracted entity/relationship graphs and Leiden hierarchical community summaries at index time—costing roughly **100x–1,000x** standard vector RAG indexing.
  - **LazyGraphRAG:** Replaces upfront LLM graph extraction with lightweight NLP concept extraction (~**0.1%** of Full GraphRAG indexing cost) and defers LLM reasoning to query time using a tunable **relevance test budget** for global/multi-hop sensemaking.

*(Sources: `SRC-044`, `SRC-045`; see Section 8 for pinned `ranx`/`ragas` versions.)*

Now that you understand the mechanics behind chunking, hybrid RRF, filterable HNSW, and grounded citations, let us see how they look in code—starting with a 13-line pure-Python "Hello RAG" trace before introducing external SDKs.

---

## 5. Engineering patterns and implementation

### "Hello RAG": 13-Line Pure-Python RRF Trace
Before wiring up external vector databases or SDKs, run this minimal 13-line Python trace in your head or terminal to see how lexical and dense rankings fuse via Reciprocal Rank Fusion (`k = 60`):

```python
chunks = {
    "c1": "POL-8841 OEM windshield deductible is $250.",
    "c2": "Comprehensive glass coverage waives calibration fees.",
    "c3": "Standard collision deductible is $500.",
}
bm25_ranks = ["c1", "c2", "c3"]   # Exact code POL-8841 ranks c1 #1
dense_ranks = ["c2", "c1", "c3"]  # Semantic similarity ranks c2 #1
rrf = {cid: 0.0 for cid in chunks}
for ranking in (bm25_ranks, dense_ranks):
    for rank, cid in enumerate(ranking, start=1):
        rrf[cid] += 1.0 / (60 + rank)
print(sorted(rrf.items(), key=lambda x: x[1], reverse=True))
# [('c1', 0.03252...), ('c2', 0.03252...), ('c3', 0.03174...)]
```

Notice how `c1` (which matched the exact policy ID) and `c2` (which matched the semantic concept) tie at the top, while `c3` drops below both—without ever normalizing incompatible raw BM25 and cosine score scales. Next, let us scale this pattern to production SDKs and our offline `P2` pipeline.

### Recommended Python 3.12+ patterns

#### Pattern 1: Guarded Live API Stack (`docling`, `qdrant-client`, `pgvector`, `ranx`, `ragas`, `anthropic`)

1. **Structure-aware parsing & chunking (`docling`):**
```python
# PSEUDOCODE: Requires `docling>=2.154.0` and `docling-core[chunking]`
from docling.document_converter import DocumentConverter
from docling.chunking import HybridChunker

doc = DocumentConverter().convert("policy_8841.pdf").document
chunker = HybridChunker(tokenizer="sentence-transformers/all-MiniLM-L6-v2")
chunks = [chunker.contextualize(c) for c in chunker.chunk(dl_doc=doc)]
```

2. **Filter-aware hybrid retrieval (`qdrant-client` + `pgvector`):**
```python
# PSEUDOCODE: Requires live `qdrant-client>=1.20.0`
from qdrant_client import QdrantClient, models

qdrant = QdrantClient(url="http://localhost:6333")
hits = qdrant.query_points(
    collection_name="claims_policies",
    prefetch=[
        models.Prefetch(query=[0.1, 0.2], using="dense", limit=30),
        models.Prefetch(query=models.SparseVector(indices=[1, 9], values=[1.4, 0.9]), using="bm25", limit=30),
    ],
    query=models.FusionQuery(fusion=models.Fusion.RRF),
    query_filter=models.Filter(
        must=[models.FieldCondition(key="tenant_id", match=models.MatchValue(value="tenant_alpha"))]
    ),
    search_params=models.SearchParams(
        acorn=models.AcornSearchParams(enable=True, max_selectivity=0.4)
    ),
    limit=5,
)
```

For `pgvector` (Postgres), set iterative scan per transaction:
```sql
BEGIN;
SET LOCAL hnsw.iterative_scan = 'relaxed_order';
SET LOCAL hnsw.max_scan_tuples = 20000;
SELECT chunk_id, text FROM policy_chunks
WHERE tenant_id = 'tenant_alpha' AND tombstoned = FALSE
ORDER BY embedding <=> $1 LIMIT 5;
COMMIT;
```

3. **Grounded Citations API (`anthropic`) — without `output_config.format`:**
```python
# PSEUDOCODE: Requires `anthropic>=2.14.0` and `ANTHROPIC_API_KEY`
import anthropic

client = anthropic.Anthropic(timeout=30.0, max_retries=2)
resp = client.messages.create(
    model="claude-sonnet-5-5",
    max_tokens=512,
    messages=[{
        "role": "user",
        "content": [
            {"type": "document", "source": {"type": "text", "media_type": "text/plain",
             "data": "POL-8841 OEM windshield deductible is $250."},
             "title": "Policy 8841", "citations": {"enabled": True}},
            {"type": "text", "text": "What is the OEM windshield deductible?"},
        ],
    }],
)
```

4. **IR & Grounded Evaluation (`ranx` + `ragas`):**
```python
# PSEUDOCODE: Requires `ranx>=0.3.21` and `ragas>=0.4.0`
from ranx import Qrels, Run, evaluate
from ragas.llms import llm_factory
from ragas.metrics.collections import Faithfulness

qrels = Qrels({"q1": {"chunk_alpha_1": 1}})
run = Run({"q1": {"chunk_alpha_1": 0.92, "chunk_alpha_2": 0.41}})
ir_scores = evaluate(qrels, run, ["recall@5", "mrr", "ndcg@5"])

# Ragas 0.4.x async collections pattern
faithfulness = Faithfulness(llm=llm_factory("claude-sonnet-5-5"))
# result = await faithfulness.ascore(user_input=..., response=..., retrieved_contexts=...)
# score = result.value
```

#### Pattern 2: Offline Reference Architecture ([rag_pipeline.py](./rag_pipeline.py))
Our runnable Python 3.12+ module implements the complete `P2` (*Insurance Claims AI*) pipeline offline using stdlib only:
1. **`StructureAwareChunker`:** Preserves heading paths, markdown tables, `1-indexed` `[PAGE N]` markers, `0-indexed` char offsets, SHA-256 hashes, and Contextual Retrieval prefixes.
2. **`KnowledgeBase`:** Handles CDC incremental versioning (`inserted` / `updated` / `skipped_stale_version`), SHA-256 deduplication, and GDPR `gdpr_delete()` tombstones + `compact_tombstones()`.
3. **`BM25Index` + `DeterministicDenseIndex` + `reciprocal_rank_fusion`:** Okapi BM25 baseline, MRL-truncated (`truncate_mrl`) & binary-quantized (`quantize_binary`) dense vectors with cosine rescoring, fused via `1 / (60 + rank)`.
4. **Pre-Filter vs. Post-Filter & `CrossEncoderReranker`:** Demonstrates `retrieve_post_filter` recall collapse vs. `retrieve_pre_filter` strict tenant/ACL enforcement and joint query-chunk reranking.
5. **`GroundedCitationFormatter` + IR Metrics:** Validates `0-indexed` char/block and `1-indexed` PDF page coordinates, blocks `citations + output_config.format` (`400` guard), abstains when evidence is missing, and computes `Recall@K`, `Precision@K`, `MRR`, and `nDCG@K`.

### Worked example
Run syntax verification, the 12-test `unittest` suite, and the `P2` demo from the repository root:

```bash
python -m py_compile 04-RAG-AND-KNOWLEDGE-SYSTEMS/rag_pipeline.py 04-RAG-AND-KNOWLEDGE-SYSTEMS/tests/test_rag_pipeline.py
python -m unittest discover -s 04-RAG-AND-KNOWLEDGE-SYSTEMS/tests -v
python 04-RAG-AND-KNOWLEDGE-SYSTEMS/rag_pipeline.py
```

Observed output:
```text
Ran 12 tests in 0.669s

OK
Ingested alpha-glass-policy: action=inserted, chunks=2
Post-filter authorized=0/3 (recall_collapsed=True)
Pre-filter authorized=2 (recall_collapsed=False)
Grounded abstained=False, citation_type=page_location, page=1
GDPR deleted chunks=2, purged=2, post_delete_abstained=True
```

**What this output proves:** First, `Post-filter authorized=0/3` demonstrates how a global top-3 search gets completely filled by `tenant_beta` chunks before ACL filtering runs, whereas `Pre-filter authorized=2` recovers both matching `tenant_alpha` chunks immediately. Second, after `gdpr_delete()`, the pipeline immediately blocks those chunks (`post_delete_abstained=True`) instead of leaking erased claimant records.

Now that you have seen the working pipeline in action, the decision guide below helps you choose the right retrieval, chunking, and vector-store options for your workload constraints.

---

## 6. Alternatives and trade-offs

### Decision guide

| Option | Best When | Avoid When | Cost & Latency | Reliability & Complexity | Security & Ops Impact |
|---|---|---|---|---|---|
| **BM25-Only Baseline** | Exact policy IDs, SKUs, error codes, or initial benchmark baseline (`SRC-041`) | Paraphrased/synonym queries (*"broken front glass"* vs. *"windshield"*) | Lowest CPU/RAM; sub-10ms | Very high predictability; zero embedding drift | Easy ACL SQL/filter integration |
| **Hybrid RRF + Cross-Encoder Rerank** | Production enterprise QA needing both exact codes and semantic recall (`SRC-041`, `SRC-043`) | Ultra-low-latency autocomplete (`< 15ms` SLA) | Moderate; reranker adds `30–120ms` on top-`k` | High recall & precision; 2-stage pipeline | Must enforce ACL **before** or during retrieval |
| **Contextual Retrieval (`SRC-014`)** | Complex policies with pronouns/ambiguous tables; `-49%` to `-67%` failure reduction | Rapidly streaming ephemeral logs where LLM index cost isn't justified | 1 LLM call/chunk at index time (up to `90%` off via prompt caching) | High retrieval gain; enriches both BM25 & dense | Cache parent doc prefix; watch PII in prefixes |
| **Late Chunking (`SRC-039`)** | Long cohesive documents where per-chunk LLM indexing is too expensive | Short isolated snippets or when BM25 lexical enrichment is primary bottleneck | Single long-context embed pass; zero LLM calls | Preserves cross-chunk attention; no BM25 enrichment | Requires long-context embedding model |
| **`pgvector` (`iterative_scan`)** | Existing Postgres stack, transactional CDC + ACL joins (`0.8.2+`, `SRC-042`) | Billion-scale multi-shard ANN needing dedicated distributed vector engine | Low ops overhead; `max_scan_tuples` bounds tail latency | Mature SQL ACID; patch `>=0.8.2` for `CVE-2026-3172` | Native Postgres RLS / SQL `WHERE` + tombstones |
| **Qdrant (`Prefetch` + ACORN-1)** | High-QPS hybrid dense+sparse with selective multi-tenant ACLs (`1.20.0`, `SRC-042`) | Simple `<50K` row apps already on Postgres | Fast in-memory/mmap HNSW + quantization | Native RRF + `AcornSearchParams`; separate service | Payload index on `tenant_id` required |
| **Full GraphRAG vs. LazyGraphRAG (`SRC-044`)** | **LazyGraphRAG** for corpus-wide global sensemaking on a budget (~`0.1%` index cost) | Simple single-doc fact lookup (use Hybrid RAG instead) | Full: `100x–1,000x` vector RAG index cost; Lazy: deferred query budget | Lazy avoids massive upfront graph rebuilds on CDC | Access control over shared graph edges is complex |

**Decision rule:** Always start with a **BM25 baseline** (`SRC-041`) before adding dense vectors; upgrade to **Hybrid RRF + Cross-Encoder Rerank** when synonym/paraphrase recall lags; enforce **filter-before-retrieval** (`pgvector` `iterative_scan` or Qdrant `AcornSearchParams`) for multi-tenant ACLs; and choose **LazyGraphRAG** over Full GraphRAG whenever global sensemaking is needed on a changing corpus.

---

## 7. Production and failure modes

### Production concerns & failure scenarios

1. **HNSW Post-Filter Recall Collapse on Selective Tenant ACLs**
   - **Symptom:** Minority tenants (`<5%` of corpus) receive `"Insufficient evidence"` even when matching policy documents exist.
   - **Evidence:** `retrieve_post_filter` logs `raw_candidates_before_acl=20`, `authorized_count=0`, `recall_collapsed=True`.
   - **Root cause:** Global HNSW top-`k` filled all `k` slots with majority-tenant chunks before applying `tenant_id` / `acl_roles` filtering.
   - **Immediate remediation & permanent fix:** Switch to filter-before-retrieval: enable `hnsw.iterative_scan = 'relaxed_order'` (`pgvector`) or `AcornSearchParams(enable=True, max_selectivity=0.4)` (`qdrant-client`), and index `tenant_id` as a payload/B-tree key.
   - **Regression test & monitoring:** `test_post_filter_collapses_recall_while_pre_filter_succeeds`; alert when `authorized_count == 0` on tenants with active documents.

2. **`400 Bad Request` Combining `citations` with `output_config.format`**
   - **Symptom:** Grounded claims endpoint crashes with HTTP `400` after enabling structured JSON schema output alongside Citations API.
   - **Evidence:** `400 invalid_request_error` rejecting `citations` + `output_config.format` in the same `messages.create()` call.
   - **Root cause:** Anthropic's Citations API (`citations={"enabled": True}`) is incompatible with `output_config.format`.
   - **Immediate remediation & permanent fix:** Enforce `validate_citations_request_compatibility()` pre-flight, and split into a two-step pipeline (cite first -> parse structured JSON second) or use tool use.
   - **Regression test & monitoring:** `test_citations_incompatible_with_output_config_format`; alert on `4xx` spikes after schema deployments.

3. **GDPR Erasure Leakage & Stale Policy Version Serving**
   - **Symptom:** Deleted claimant notes or superseded `$500` deductibles continue appearing in answers for hours after deletion/update.
   - **Evidence:** Retrieved chunk shows `version=1` or `doc_id` present in `TombstoneRecord` audit log.
   - **Root cause:** CDC ingestion did not supersede old chunks (`tombstoned=True`), or deletion relied on an asynchronous nightly batch instead of immediate query-time tombstone filtering.
   - **Immediate remediation & permanent fix:** Route all updates/deletes through `KnowledgeBase.upsert_document()` and `gdpr_delete()` with immediate `tombstoned=True` filtering and scheduled `compact_tombstones()`.
   - **Regression test & monitoring:** `test_gdpr_delete_and_compaction` and `test_cdc_versioning_and_sha256_deduplication`.

4. **Off-by-One Citation Coordinates & Unpatched `pgvector` (`CVE-2026-3172`)**
   - **Symptom:** UI highlights the wrong PDF page (`page 0` crash) or truncated text, or security scanner flags `pgvector < 0.8.2`.
   - **Evidence:** `CitationSpan` raises `ValueError` on `start_page_number=0`; DB banner reports `pgvector 0.8.0`/`0.8.1`.
   - **Root cause:** Treating PDF `page_location` as `0-indexed` (it is **`1-indexed`**, whereas `char_location` and `content_block_location` are **`0-indexed`**), or running `pgvector < 0.8.2` before the `CVE-2026-3172` security patch.
   - **Immediate remediation & permanent fix:** Validate all spans with `CitationSpan`, and upgrade Postgres `pgvector` to `>=0.8.2` (`0.8.7` latest).
   - **Regression test & monitoring:** `test_citation_index_validation_rules`; pin minimum `pgvector` version in infra-as-code checks.

### Common mistakes
- **Skipping the BM25 baseline:** Deploying dense embeddings without measuring BM25 first hides chunking bugs and loses exact policy-ID recall.
- **Assuming `pgvector` `iterative_scan` is unlimited:** Leaving `hnsw.max_scan_tuples` uncalibrated on huge tables can spike p99 query latency.
- **Forgetting prompt caching during Contextual Retrieval:** Paying `1.0x` input tokens per chunk instead of `0.1x` cached reads inflates indexing bills by up to 10x.

With the core failure modes mapped out, the next section pins the exact SDK versions, CVE thresholds, and cloud-provider parity rules as of `2026-11-30`.

---

## 8. Claude ecosystem and current platform specifics

- **Verification Status & Date (`2026-11-30`):**
  - Anthropic Citations API (`citations={"enabled": True}`, `char_location`, `page_location`, `content_block_location`): **`GA`** (`SRC-015`).
  - `docling` (`2.154.0` PyPI, `DocumentConverter` + `HybridChunker`): **`Active`** (`SRC-038`).
  - `pgvector` (Postgres `0.8.7` / `0.8.2` `CVE-2026-3172` fix; Python `pgvector` `0.5.1`) & `qdrant-client` (`1.20.0`): **`Current`** (`SRC-042`).
  - `ranx` (`0.3.21`) & `ragas` (`0.4.4` collections API): **`Active`** (`SRC-045`).

### Cloud & Vector Store Parity Matrix (`SRC-013`, `SRC-015`, `SRC-042`, `SRC-076`, `SRC-078`)

| Capability | Anthropic Direct API | Amazon Bedrock | Google Vertex AI | Microsoft Foundry |
|---|---|---|---|---|
| **Citations API (`citations={"enabled": True}`)** | `GA` (`SRC-015`); incompatible with `output_config.format` (`400`) | Supported on native `InvokeModel` / `mantle`; verify `Converse` wrapper parity (`SRC-013`) | Supported via native Messages endpoint (`SRC-013`, `SRC-076`) | Supported on native Messages endpoint; avoid unsupported features (`400`, `SRC-013`, `SRC-078`) |
| **Contextual Retrieval + Prompt Caching** | `GA` (`SRC-009`, `SRC-014`) | `InvokeModel` / `mantle` caching; **not** `Converse` (`SRC-013`) | Native Messages caching (`SRC-013`) | Native Messages caching (`SRC-013`) |
| **Managed / Hybrid Vector Store Pairing** | Bring your own (`pgvector` `0.8.7` / Qdrant `1.20.0`) | OpenSearch Serverless / Aurora `pgvector` (`SRC-042`) | Vertex AI Vector Search / Cloud SQL `pgvector` (`SRC-076`) | Azure AI Search (OData ACL security trimming + RRF) / Postgres `pgvector` (`SRC-042`, `SRC-078`) |

---

## 9. Hands-on exercises

### 9.1 Beginner warm-up
- **Setup & Goal:** Run `python 04-RAG-AND-KNOWLEDGE-SYSTEMS/rag_pipeline.py` and inspect how `retrieve_post_filter` vs. `retrieve_pre_filter` behave when `tenant_beta` owns 8 matching documents and `tenant_alpha` owns 1.
- **Acceptance criteria & expected output:** Observe `Post-filter authorized=0/3 (recall_collapsed=True)` and `Pre-filter authorized=2 (recall_collapsed=False)`, followed by `post_delete_abstained=True` after `gdpr_delete()`.

### 9.2 Core implementation exercise
- **Setup & Goal:** Add a `LateChunkingSimulator` or `score_bm25_vs_hybrid` evaluation helper in [rag_pipeline.py](./rag_pipeline.py) that compares `BM25Index`-only retrieval against `retrieve_pre_filter` (BM25 + Dense + RRF + Reranker) using `evaluate_retrieval()` on a 5-query `qrels` set.
- **Acceptance criteria, test instructions & solution rubric:** Add >= 2 unit tests in [tests/test_rag_pipeline.py](./tests/test_rag_pipeline.py) asserting `Recall@3`, `MRR`, and `nDCG@3` are computed deterministically and hybrid RRF >= BM25-only on paraphrased queries.
  - **Pass:** All existing 12 tests + >= 2 new tests pass via `python -m unittest discover -s 04-RAG-AND-KNOWLEDGE-SYSTEMS/tests -v`.
  - **Partial:** Metrics compute correctly on exact queries, but no paraphrased query test exists.
  - **Fail:** `unittest` fails or metrics return `> 1.0`.

### 9.3 Debugging or failure exercise
- **Broken artifact / failure symptom:** A `P2` claims service fails in two ways: (1) requests with `citations={"enabled": True}` and `output_config={"format": {"type": "json_schema", ...}}` throw `400 Bad Request`; (2) a PDF citation builder passes `start_page_number=0` for page 1.
- **Diagnosis & fix rubric:** Use `validate_citations_request_compatibility()` and `CitationSpan` to catch both defects pre-flight, refactor the call into a two-step cite-then-structure flow, and verify with unit tests.

### 9.4 Architecture decision exercise
- **Constraints & SLA:** Your Insurance Claims AI (`P2`) indexes 200,000 multi-tenant policy PDFs (updated hourly via CDC, strict GDPR erasure within 60 seconds, 120 QPS hybrid search, `< 350ms` p95 latency) plus a quarterly global trend-analysis report across all claims.
- **Required ADR / trade-off rubric:** Write a 1-page ADR justifying: (a) `docling` `HybridChunker` + Contextual Retrieval (with `1h` prompt caching) vs. Late Chunking, (b) `pgvector` `0.8.7` (`iterative_scan='relaxed_order'`) vs. Qdrant `1.20.0` (`Prefetch` + `AcornSearchParams`), (c) immediate GDPR tombstones + compaction, and (d) LazyGraphRAG vs. Full GraphRAG for the quarterly global report.

### 9.5 Stretch challenge
- **Extended production constraint:** Extend `KnowledgeBase.retrieve_pre_filter()` to accept a `max_scan_tuples: int` budget (modeling `pgvector` `hnsw.max_scan_tuples`) and track `tuples_scanned` across `DeterministicDenseIndex.search()`, plus implement a two-step `cite_then_extract()` helper that extracts structured deductible fields strictly from `GroundedResponse.citations`.
- **Validation criteria:** All 12 existing tests plus >= 3 new tests pass offline via `python -m unittest discover -s 04-RAG-AND-KNOWLEDGE-SYSTEMS/tests -v`.

### Completion gate
Verify all 7 criteria before marking `M04` complete:
1. Explain ingestion, BM25 + RRF, HNSW pre-filtering, Contextual Retrieval vs. Late Chunking, Citations, and LazyGraphRAG in plain language.
2. Implement structure-aware chunking, CDC/GDPR tombstones, hybrid RRF, reranking, and citation validation in Python 3.12+ ([rag_pipeline.py](./rag_pipeline.py)).
3. Pass all `unittest` cases (`python -m unittest discover -s 04-RAG-AND-KNOWLEDGE-SYSTEMS/tests -v`).
4. Diagnose HNSW post-filter recall collapse, `citations + output_config.format` `400` errors, and `0-indexed`/`1-indexed` coordinate bugs.
5. Complete the Exercise 9.4 ADR with explicit cost, latency, and compliance trade-offs.
6. Pass Section 12 closed-book Q&A and all 3 scenarios.
7. Integrate `KnowledgeBase` + `GroundedCitationFormatter` into your `P2` (*Tenant-Aware Knowledge Assistant*) deliverable.

---

## 10. Certification lens

### Developer certification lens (`CCDV-F` / `CCDV-P`)
- **Citations API Precision (`SRC-015`):** Know exact indexing rules (`char_location` and `content_block_location` are `0-indexed` with exclusive char end; `page_location` is `1-indexed`; `document_index` is `0-indexed`) and that combining `citations={"enabled": True}` with `output_config.format` returns `400 Bad Request` (use tool use or two-step cite-then-structure).
- **Hybrid Search & Filterable HNSW (`SRC-041`, `SRC-042`):** Know RRF formula (`1 / (k + rank)`, `k=60`), `pgvector` `hnsw.iterative_scan` (`relaxed_order`/`strict_order`, `max_scan_tuples`), `qdrant-client` `Prefetch` + `FusionQuery(Fusion.RRF)` + `AcornSearchParams`, and `ranx`/`ragas` `0.4.x` (`collections` + `llm_factory` + `ascore().value`).

### Architect certification lens (`CCAR-P`)
- **Multi-Tenant Security & Compliance (`SRC-042`):** Reject post-filtering on selective tenant/role ACLs; mandate filter-before-retrieval (`ACORN-1` / `iterative_scan` / Azure OData ACLs), `pgvector >= 0.8.2` (`CVE-2026-3172` patch), CDC versioning, and immediate GDPR tombstones + compaction.
- **Cost & Architecture Selection (`SRC-014`, `SRC-039`, `SRC-044`):** Justify Contextual Retrieval (with prompt caching) vs. Late Chunking, and LazyGraphRAG (~`0.1%` indexing cost) vs. Full GraphRAG (`100x–1,000x` indexing cost) against explicit SLA and budget constraints.

---

## 11. Summary and refresher

- **Key takeaways:**
  - Parse structure first (`docling` `DocumentConverter` + `HybridChunker`), deduplicate via content hashes, version via CDC, and erase via immediate tombstones + compaction.
  - Always build a **BM25 baseline** first, fuse with dense vectors via **RRF** (`1 / (60 + rank)`), and refine top candidates with a **cross-encoder reranker**.
  - Never post-filter HNSW on selective tenant ACLs; use `pgvector` `iterative_scan` (`>=0.8.2`) or Qdrant `Prefetch` + `AcornSearchParams` (ACORN-1).
  - Contextual Retrieval cuts retrieval failures by **49%** (**67%** with reranking); Late Chunking preserves cross-chunk attention without per-chunk LLM calls; LazyGraphRAG cuts Full GraphRAG indexing cost by ~99.9%.
  - Anthropic Citations (`char_location` `0-indexed` exclusive end, `page_location` `1-indexed`) **cannot** be combined with `output_config.format` (`400 Bad Request`).
- **Rules of thumb & decision checklist:**
  - [ ] Did we benchmark BM25 alone before adding dense vectors and reranking?
  - [ ] Are `tenant_id` and `acl_roles` enforced *before* or *during* HNSW traversal?
  - [ ] Do CDC updates supersede old versions and GDPR deletes immediately tombstone chunks?
  - [ ] Are Citations requests free of `output_config.format` and validated for `1-indexed` PDF pages?
- **Common traps:** Post-filtering HNSW (`recall_collapsed=True`); combining `citations` with `output_config.format` (`400`); treating PDF `page_location` as `0-indexed`; running unpatched `pgvector < 0.8.2`.

### Resources
1. **Introducing Contextual Retrieval** — Anthropic (`T1`, Checked `2026-11-30`): https://www.anthropic.com/news/contextual-retrieval — 49%/67% failure reduction & prompt caching (`SRC-014`).
2. **Citations — Claude Docs** — Anthropic (`T1`, Checked `2026-11-30`, `GA`): https://platform.claude.com/docs/en/build-with-claude/citations — `0-indexed` char/block, `1-indexed` PDF page, `output_config.format` `400` (`SRC-015`).
3. **`docling` on PyPI** — LF AI & Data (`T1`, Checked `2026-11-30`, `2.154.0`): https://pypi.org/project/docling/ — `DocumentConverter` + `HybridChunker` (`SRC-038`).
4. **Late Chunking (`arXiv:2409.04701`)** — Jina AI (`T1`, Checked `2026-11-30`): https://arxiv.org/abs/2409.04701 — Full-document attention before chunk mean pooling (`SRC-039`).
5. **Embedding Quantization & Matryoshka** — Hugging Face (`T1`, Checked `2026-11-30`): https://huggingface.co/blog/embedding-quantization — MRL truncation, binary/scalar quantization + rescoring (`SRC-040`).
6. **RRF Retriever** — Elastic (`T1`, Checked `2026-11-30`): https://www.elastic.co/guide/en/elasticsearch/reference/current/rrf-retriever.html — BM25 + dense RRF `1/(k+rank)` (`SRC-041`).
7. **Qdrant Hybrid Queries & `pgvector` Iterative Scan** — Qdrant / `pgvector` (`T1`, Checked `2026-11-30`, `qdrant-client 1.20.0`, `pgvector 0.8.7`): https://qdrant.tech/documentation/concepts/hybrid-queries/ — `Prefetch`, `AcornSearchParams`, `hnsw.iterative_scan`, `CVE-2026-3172` (`SRC-042`).
8. **Cross-Encoders** — Sentence Transformers (`T1`, Checked `2026-11-30`): https://www.sbert.net/docs/cross_encoder/pretrained_models.html — Bi-encoder retrieve -> cross-encoder rerank (`SRC-043`).
9. **GraphRAG & LazyGraphRAG** — Microsoft Research (`T1`, Checked `2026-11-30`): https://microsoft.github.io/graphrag/ — `100x–1,000x` Full vs. `~0.1%` LazyGraphRAG (`SRC-044`).
10. **Ragas (`0.4.x`) & `ranx` (`0.3.21`)** — Ragas / PyPI (`T1/T2`, Checked `2026-11-30`): https://docs.ragas.io/ — `ragas.metrics.collections`, `llm_factory`, `ascore()`, IR metrics (`SRC-045`).

---

## 12. Knowledge check and Q&A

### Questions

**Q1 (Contextual Retrieval — Objective 1 & 2):** According to Anthropic's Contextual Retrieval benchmarks (`SRC-014`), what reduction in retrieval failures is achieved by combining Contextual Embeddings + Contextual BM25, and then adding reranking?
- A) 10% and 15%
- B) 49% and 67%
- C) 85% and 99%
- D) 0% unless Late Chunking is disabled

**Q2 (Late Chunking vs. Contextual Retrieval — Objective 2):** How does Late Chunking (`arXiv:2409.04701`) preserve cross-chunk context without per-chunk LLM calls?
- A) It runs an LLM summarizer on every sentence
- B) It passes the full document through a long-context embedding model *before* applying mean pooling at chunk boundaries
- C) It pads every chunk with 500 random tokens
- D) It replaces dense vectors with BM25

**Q3 (Filterable HNSW — Objective 5):** A multi-tenant `pgvector` table (`0.8.7`) has 1M chunks, only 1% belonging to `tenant_alpha`. `ORDER BY embedding <=> $1 LIMIT 5` with `WHERE tenant_id = 'tenant_alpha'` returns only 1 row. What fixes this?
- A) Switching from `LIMIT 5` to `LIMIT 1`
- B) Enabling `SET hnsw.iterative_scan = 'relaxed_order'` (or `'strict_order'`) with calibrated `hnsw.max_scan_tuples`
- C) Removing the `WHERE tenant_id` clause and filtering in Python after `LIMIT 5`
- D) Downgrading `pgvector` to `0.8.0`

**Q4 (Qdrant Hybrid + ACORN-1 — Objective 3 & 5):** In `qdrant-client` `1.20.0`, which parameter enables ACORN-1 filter-aware HNSW traversal alongside `Prefetch` + `FusionQuery(fusion=Fusion.RRF)`?
- A) `search_params=SearchParams(acorn=AcornSearchParams(enable=True, max_selectivity=0.4))`
- B) `with_payload=False`
- C) `ef_construct=16`
- D) `output_config={"format": "rrf"}`

**Q5 (Citations API Compatibility — Objective 5):** What happens when you send `citations={"enabled": True}` and `output_config={"format": {"type": "json_schema", ...}}` in the same Anthropic API request?
- A) The API returns JSON with inline citations automatically
- B) The API silently disables citations
- C) The API returns `400 Bad Request`
- D) The API switches to `page_location`

**Q6 (Citations Indexing — Objective 3 & 5):** Which coordinate rule is accurate for Anthropic's Citations API (`SRC-015`)?
- A) `page_location` is `0-indexed`; `char_location` is `1-indexed`
- B) `char_location` (`end_char_index` exclusive) and `content_block_location` are `0-indexed`; `page_location` is `1-indexed`; `document_index` is `0-indexed`
- C) All four indices are `1-indexed`
- D) `document_index` is `1-indexed`

**Q7 (RRF Mechanics — Objective 1 & 4):** A chunk ranks `#1` in BM25 and `#3` in dense retrieval with RRF smoothing constant `k=60`. What is its RRF score?
- A) `1/61 + 1/63`
- B) `1/60 + 3/60`
- C) `(1 + 3) / 60`
- D) `0.5 * (1 + 3)`

**Q8 (Security & Patching — Objective 5):** Why must `pgvector` deployments be upgraded to at least `0.8.2` (`0.8.7` latest)?
- A) `0.8.2` introduced `LIMIT`
- B) `0.8.2` patched `CVE-2026-3172`
- C) `0.8.2` removed HNSW
- D) `0.8.1` did not support `SELECT`

**Q9 (GraphRAG Economics — Objective 2 & 6):** Compared to Full GraphRAG (`arXiv:2404.16130`), roughly what indexing cost does LazyGraphRAG incur?
- A) `10x` higher indexing cost
- B) Equal indexing cost (`100%`)
- C) Approximately `0.1%` of Full GraphRAG's indexing cost
- D) Zero query-time cost

**Q10 (Evaluation APIs — Objective 4):** Which `ragas` `0.4.x` (`0.4.4`) pattern computes a metric score?
- A) `ragas.legacy.eval_sync()`
- B) `ragas.metrics.collections` + `llm_factory` + `await metric.ascore(...)` returning `.value`
- C) `ranx.Qrels.ascore()`
- D) `docling.HybridChunker.score()`

### Scenario practice

**Scenario 1 (Easy — Baseline Discipline):**
Your team wants to deploy a dense-only vector search + LLM pipeline for `P2` insurance claims without building a BM25 baseline or `qrels` evaluation set first. Why should you block this launch, and what 3-step baseline should you require?

**Scenario 2 (Medium — Multi-Tenant Recall Collapse & Citations `400`):**
In staging, `P2` exhibits two bugs: (1) `tenant_alpha` (2% of chunks) gets `0` results on `post_filter` queries for `"OEM windshield deductible"`, and (2) enabling `output_config.format` alongside `citations={"enabled": True}` returns `400 Bad Request`. Diagnose both root causes and specify the exact fixes.

**Scenario 3 (Hard — Regulated Multi-Cloud Claims Knowledge Platform):**
Design `P2` for 500,000 policy PDFs across 400 enterprise tenants with: (a) `< 60s` GDPR erasure SLA, (b) hourly CDC policy updates, (c) quarterly corpus-wide trend queries, and (d) strict grounded citations + structured JSON claim extraction. Justify ingestion, vector store (`pgvector` vs. Qdrant), GraphRAG vs. LazyGraphRAG, and the two-step Citations workaround.

---

### Answer key & distractor rationales

- **Q1: B.**
  - *Key evidence:* Contextual Embeddings + Contextual BM25 reduces retrieval failures by **49%**, and adding reranking reduces failures by **67%** (`SRC-014`).
  - *Distractors:* A, C, and D fabricate numbers or conditions.
  - *Principle:* Prepending situational context fixes both lexical and semantic blind spots.

- **Q2: B.**
  - *Key evidence:* Late Chunking transforms the full document through a long-context embedding model before mean pooling chunk spans (`SRC-039`).
  - *Distractors:* A describes Contextual Retrieval, not Late Chunking; C and D are false.
  - *Principle:* Full-document self-attention before pooling preserves cross-chunk references cheaply.

- **Q3: B.**
  - *Key evidence:* `pgvector` `0.8.0+` `hnsw.iterative_scan` (`relaxed_order`/`strict_order`) continues scanning past filtered-out tuples up to `hnsw.max_scan_tuples` (`SRC-042`).
  - *Distractors:* A reduces results further; C is post-filtering (the root cause); D downgrades and re-exposes `CVE-2026-3172`.
  - *Principle:* Selective predicates on HNSW require iterative or filter-aware traversal.

- **Q4: A.**
  - *Key evidence:* `qdrant-client` `1.20.0` exposes ACORN-1 via `SearchParams(acorn=AcornSearchParams(enable=True, max_selectivity=0.4))` (`SRC-042`).
  - *Distractors:* B drops payload; C is an index build param; D is invalid.
  - *Principle:* ACORN-1 prevents HNSW graph disconnection under selective filters.

- **Q5: C.**
  - *Key evidence:* Combining `citations={"enabled": True}` with `output_config.format` returns **`400 Bad Request`** (`SRC-015`).
  - *Distractors:* A is false (the API rejects the combined request rather than returning JSON with inline citations); B is false (citations are not silently disabled—the call fails with `400`); D is false (the API does not fall back or switch to `page_location`).
  - *Principle:* Separate citation generation from schema-constrained formatting via tool use or a two-step pipeline.

- **Q6: B.**
  - *Key evidence:* `char_location` (`0-indexed`, exclusive end), `content_block_location` (`0-indexed`), `document_index` (`0-indexed`), and `page_location` (`1-indexed`) (`SRC-015`).
  - *Distractors:* A, C, and D mix up `0-indexed` vs. `1-indexed` coordinates.
  - *Principle:* Validate citation index bases explicitly to prevent off-by-one highlights.

- **Q7: A.**
  - *Key evidence:* $\text{RRF} = \sum \frac{1}{k + \text{rank}}$ gives `1/(60+1) + 1/(60+3) = 1/61 + 1/63` (`SRC-041`).
  - *Distractors:* B, C, and D use wrong numerators/formulas.
  - *Principle:* RRF fuses heterogeneous retrievers by rank alone.

- **Q8: B.**
  - *Key evidence:* `pgvector` `0.8.2` patched `CVE-2026-3172` (`SRC-042`).
  - *Distractors:* A is false (`LIMIT` has been supported in PostgreSQL since inception; `0.8.2` is a security fix); C is false (`0.8.2` kept HNSW and patched its parallel index-build overflow); D is false (`SELECT` worked in `0.8.1`—the issue was `CVE-2026-3172`).
  - *Principle:* Track vector-extension CVEs as critical data-plane dependencies.

- **Q9: C.**
  - *Key evidence:* LazyGraphRAG uses lightweight NLP concept extraction at ~**0.1%** of Full GraphRAG's indexing cost and defers LLM reasoning to query time (`SRC-044`).
  - *Distractors:* A, B, and D invert or misstate the cost profile.
  - *Principle:* Defer expensive LLM graph synthesis to query time when corpora update frequently.

- **Q10: B.**
  - *Key evidence:* `ragas` `0.4.x` uses `ragas.metrics.collections` + `llm_factory` + `await metric.ascore(...)` returning `.value` (`SRC-045`).
  - *Distractors:* A, C, and D invent non-existent APIs.
  - *Principle:* Use the current `ragas` `0.4.x` async collections API rather than deprecated v0.1/v0.2 patterns.

#### Scenario Rubrics
- **Scenario 1:** Block launch. Dense-only search misses exact policy codes and has no regression benchmark. Require: (1) a curated `qrels` dataset, (2) a `BM25Index` baseline measured with `Recall@K`, `MRR`, and `nDCG@K` (`ranx`), and (3) proving hybrid RRF + reranking beats BM25 before shipping.
- **Scenario 2:** (1) `post_filter` exhausted global top-`k` on majority-tenant chunks; fix by switching to pre-filter/iterative HNSW (`pgvector` `hnsw.iterative_scan='relaxed_order'` or Qdrant `Prefetch` + `AcornSearchParams`). (2) `citations={"enabled": True}` + `output_config.format` triggers `400` (`SRC-015`); fix by enforcing `validate_citations_request_compatibility()` and splitting into cite-first -> structured-extract second (or tool use).
- **Scenario 3:** (a) Ingest PDFs with `docling` `HybridChunker`, SHA-256 deduplication, CDC `version` superseding, and Contextual Retrieval cached via `1h` prompt caching; (b) enforce immediate `gdpr_delete()` tombstones + periodic compaction; (c) use Qdrant `1.20.0` (`Prefetch` + `RRF` + `AcornSearchParams`) or `pgvector >= 0.8.7` (`iterative_scan`) with `tenant_id` pre-filtering; (d) use **LazyGraphRAG** (~`0.1%` indexing cost) for quarterly global queries; (e) use a two-step Citations -> structured JSON pipeline with programmatic abstention when evidence is missing.
