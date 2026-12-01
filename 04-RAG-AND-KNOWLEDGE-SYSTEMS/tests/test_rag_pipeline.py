"""Stdlib unittest suite for Module M04 (rag_pipeline.py)."""

from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from rag_pipeline import (
    CitationSpan,
    CrossEncoderReranker,
    DocumentRecord,
    GroundedCitationFormatter,
    KnowledgeBase,
    StructureAwareChunker,
    TenantPrincipal,
    evaluate_retrieval,
    hamming_similarity,
    mean_reciprocal_rank,
    ndcg_at_k,
    optional_sdk_status,
    precision_at_k,
    quantize_binary,
    recall_at_k,
    reciprocal_rank_fusion,
    truncate_mrl,
    validate_citations_request_compatibility,
)


class TestChunkingVersioningAndDedup(unittest.TestCase):
    def test_structure_aware_chunking_preserves_headings_tables_and_pages(self) -> None:
        doc = DocumentRecord(
            doc_id="pol-101",
            tenant_id="tenant_a",
            title="Auto Coverage Manual",
            source_type="pdf",
            content=(
                "[PAGE 1]\n"
                "# Glass Coverage\n"
                "Windshield repair is covered.\n\n"
                "| Tier | Deductible |\n"
                "|---|---|\n"
                "| OEM | $250 |\n\n"
                "[PAGE 2]\n"
                "## Exclusions\n"
                "Intentional damage is excluded."
            ),
        )
        chunker = StructureAwareChunker(max_chars=220)
        chunks = chunker.chunk_document(doc)

        self.assertGreaterEqual(len(chunks), 3)
        self.assertEqual(chunks[0].page_number, 1)
        self.assertEqual(chunks[0].heading_path, "Glass Coverage")
        self.assertIn("| OEM | $250 |", chunks[1].text)
        self.assertEqual(chunks[-1].page_number, 2)
        self.assertEqual(chunks[-1].heading_path, "Glass Coverage > Exclusions")
        self.assertIn("[Doc: Auto Coverage Manual", chunks[0].contextualized_text)

    def test_cdc_versioning_and_sha256_deduplication(self) -> None:
        kb = KnowledgeBase(chunker=StructureAwareChunker(max_chars=120))
        v1 = DocumentRecord(
            doc_id="doc-dup",
            tenant_id="t1",
            title="Duplicate Policy",
            version=1,
            content=(
                "# Section A\n"
                "Standard deductible is $500.\n\n"
                "# Section B\n"
                "Standard deductible is $500."
            ),
        )
        rep1 = kb.upsert_document(v1)
        self.assertEqual(rep1.action, "inserted")
        self.assertEqual(rep1.chunks_added, 1)
        self.assertEqual(rep1.chunks_deduplicated, 1)

        # Stale version must be skipped
        stale = DocumentRecord(
            doc_id="doc-dup",
            tenant_id="t1",
            title="Duplicate Policy",
            version=1,
            content="Old content",
        )
        rep_stale = kb.upsert_document(stale)
        self.assertEqual(rep_stale.action, "skipped_stale_version")

        # Newer version supersedes v1 chunks
        v2 = DocumentRecord(
            doc_id="doc-dup",
            tenant_id="t1",
            title="Duplicate Policy",
            version=2,
            content="# Section A\nUpdated deductible is $250.",
        )
        rep2 = kb.upsert_document(v2)
        self.assertEqual(rep2.action, "updated")
        self.assertEqual(rep2.chunks_superseded, 1)
        self.assertEqual(len(kb.active_chunks), 1)
        self.assertIn("$250", kb.active_chunks[0].text)


class TestHybridRetrievalAndTenantACL(unittest.TestCase):
    def _build_multi_tenant_kb(self) -> KnowledgeBase:
        kb = KnowledgeBase(chunker=StructureAwareChunker(max_chars=300))
        for i in range(10):
            kb.upsert_document(
                DocumentRecord(
                    doc_id=f"beta-{i}",
                    tenant_id="tenant_beta",
                    title="Windshield OEM Glass Replacement Deductible",
                    content=(
                        "# Windshield OEM Glass Replacement Deductible\n"
                        "Windshield OEM glass replacement deductible is $500."
                    ),
                    acl_roles=frozenset({"adjuster"}),
                )
            )
        kb.upsert_document(
            DocumentRecord(
                doc_id="alpha-1",
                tenant_id="tenant_alpha",
                title="Alpha Auto Policy",
                content="Windshield OEM glass replacement deductible is $250.",
                acl_roles=frozenset({"adjuster"}),
            )
        )
        kb.upsert_document(
            DocumentRecord(
                doc_id="alpha-siu",
                tenant_id="tenant_alpha",
                title="Alpha SIU Fraud Note",
                content="Windshield fraud escalation requires SIU director approval.",
                acl_roles=frozenset({"siu_director"}),
            )
        )
        return kb

    def test_post_filter_collapses_recall_while_pre_filter_succeeds(self) -> None:
        kb = self._build_multi_tenant_kb()
        principal = TenantPrincipal(tenant_id="tenant_alpha", roles=frozenset({"adjuster"}))
        query = "windshield OEM glass replacement deductible"

        post_res = kb.retrieve_post_filter(query, principal, top_k=3)
        pre_res = kb.retrieve_pre_filter(query, principal, top_k=3)

        self.assertTrue(post_res.recall_collapsed)
        self.assertEqual(post_res.authorized_count, 0)
        self.assertFalse(pre_res.recall_collapsed)
        self.assertEqual(pre_res.authorized_count, 1)
        self.assertEqual(pre_res.chunks[0][0].doc_id, "alpha-1")

    def test_acl_role_isolation_blocks_siu_document(self) -> None:
        kb = self._build_multi_tenant_kb()
        adjuster = TenantPrincipal(tenant_id="tenant_alpha", roles=frozenset({"adjuster"}))
        siu = TenantPrincipal(tenant_id="tenant_alpha", roles=frozenset({"siu_director"}))

        adj_res = kb.retrieve_pre_filter("SIU fraud escalation", adjuster, top_k=5)
        siu_res = kb.retrieve_pre_filter("SIU fraud escalation", siu, top_k=5)

        self.assertTrue(all(c.doc_id != "alpha-siu" for c, _ in adj_res.chunks))
        self.assertTrue(any(c.doc_id == "alpha-siu" for c, _ in siu_res.chunks))

    def test_mrl_truncation_binary_quantization_and_rrf(self) -> None:
        vec = [0.5, -0.5, 0.5, -0.5, 0.1, 0.2, -0.3, 0.4]
        trunc = truncate_mrl(vec, 4)
        self.assertEqual(len(trunc), 4)
        self.assertAlmostEqual(sum(x * x for x in trunc), 1.0, places=5)

        b1 = quantize_binary(trunc)
        b2 = quantize_binary([-x for x in trunc])
        self.assertEqual(hamming_similarity(b1, b1, 4), 1.0)
        self.assertEqual(hamming_similarity(b1, b2, 4), 0.0)

        kb = self._build_multi_tenant_kb()
        kb._ensure_indexes()
        c_alpha = [c for c in kb.active_chunks if c.doc_id == "alpha-1"][0]
        c_siu = [c for c in kb.active_chunks if c.doc_id == "alpha-siu"][0]
        fused = reciprocal_rank_fusion(
            [[(c_alpha, 10.0), (c_siu, 5.0)], [(c_alpha, 0.9)]],
            k=60,
        )
        self.assertEqual(fused[0][0].doc_id, "alpha-1")
        self.assertAlmostEqual(fused[0][1], 2.0 / 61.0, places=6)

    def test_cross_encoder_reranker_prefers_exact_query_match(self) -> None:
        c1 = DocumentRecord(
            doc_id="d1", tenant_id="t", title="T", content="General auto policy terms."
        )
        c2 = DocumentRecord(
            doc_id="d2",
            tenant_id="t",
            title="Glass",
            content="# Windshield Calibration\nOEM windshield calibration is covered.",
        )
        chunker = StructureAwareChunker()
        ch1 = chunker.chunk_document(c1)[0]
        ch2 = chunker.chunk_document(c2)[0]
        reranked = CrossEncoderReranker().rerank(
            "OEM windshield calibration", [(ch1, 0.5), (ch2, 0.1)], top_n=2
        )
        self.assertEqual(reranked[0][0].doc_id, "d2")


class TestGDPRTombstonesAndMetrics(unittest.TestCase):
    def test_gdpr_delete_and_compaction(self) -> None:
        kb = KnowledgeBase()
        kb.upsert_document(
            DocumentRecord(
                doc_id="claimant-99",
                tenant_id="t1",
                title="Claimant Statement",
                content="Claimant reported hail damage on roof.",
            )
        )
        principal = TenantPrincipal(tenant_id="t1")
        before = kb.retrieve_pre_filter("hail damage", principal)
        self.assertEqual(before.authorized_count, 1)

        ts = datetime(2026, 11, 30, 12, 0, tzinfo=timezone.utc)
        tomb = kb.gdpr_delete("t1", "claimant-99", now=ts)
        self.assertEqual(tomb.chunks_tombstoned, 1)
        self.assertEqual(tomb.deleted_at, ts.isoformat())

        after_tomb = kb.retrieve_pre_filter("hail damage", principal)
        self.assertEqual(after_tomb.authorized_count, 0)

        purged = kb.compact_tombstones()
        self.assertEqual(purged, 1)
        self.assertEqual(len(kb.tombstones), 1)

    def test_ir_metrics_exact_values(self) -> None:
        retrieved = ["c2", "c1", "c3", "c4"]
        relevant = {"c1", "c4"}
        self.assertEqual(recall_at_k(retrieved, relevant, k=2), 0.5)
        self.assertEqual(precision_at_k(retrieved, relevant, k=2), 0.5)
        self.assertEqual(mean_reciprocal_rank({"q1": retrieved}, {"q1": relevant}), 0.5)
        self.assertGreater(ndcg_at_k(retrieved, relevant, k=4), 0.6)

        summary = evaluate_retrieval({"q1": retrieved}, {"q1": relevant}, k=2)
        self.assertEqual(summary["recall@2"], 0.5)
        self.assertEqual(summary["mrr"], 0.5)


class TestCitationsAndAbstention(unittest.TestCase):
    def test_citation_index_validation_rules(self) -> None:
        # Valid 0-indexed char_location (exclusive end)
        char_span = CitationSpan(
            location_type="char_location",
            document_index=0,
            document_title="Policy",
            cited_text="Deductible $250",
            start_char_index=0,
            end_char_index=15,
        )
        self.assertEqual(char_span.start_char_index, 0)

        # Invalid 0-indexed PDF page (PDF pages must be 1-indexed)
        with self.assertRaises(ValueError):
            CitationSpan(
                location_type="page_location",
                document_index=0,
                document_title="Policy PDF",
                cited_text="Deductible $250",
                start_page_number=0,
                end_page_number=1,
            )

        # Invalid char_location where end <= start
        with self.assertRaises(ValueError):
            CitationSpan(
                location_type="char_location",
                document_index=0,
                document_title="Policy",
                cited_text="x",
                start_char_index=5,
                end_char_index=5,
            )

    def test_citations_incompatible_with_output_config_format(self) -> None:
        with self.assertRaises(ValueError):
            validate_citations_request_compatibility(
                citations_enabled=True,
                output_config_format={"type": "json_schema", "schema": {}},
            )
        # Valid when output_config.format is None
        validate_citations_request_compatibility(
            citations_enabled=True, output_config_format=None
        )

    def test_grounded_formatter_abstains_when_evidence_missing(self) -> None:
        formatter = GroundedCitationFormatter(min_rerank_score=0.3)
        res = formatter.format_response("Does policy cover flood?", [])
        self.assertTrue(res.abstained)
        self.assertEqual(res.citations, [])
        self.assertIn("Abstaining", res.answer)

    def test_optional_sdk_status_returns_bool_map(self) -> None:
        status = optional_sdk_status()
        self.assertIn("anthropic", status)
        self.assertIn("docling", status)
        self.assertTrue(all(isinstance(v, bool) for v in status.values()))


if __name__ == "__main__":
    unittest.main()
