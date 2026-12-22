# 📚 Deep-Dive Scenario: Prompt Revision, Grounding & Full-Context vs. RAG (`CCDV-F v1.1`)

> 🔗 **Cross-Domain Synthesis:** Unifies `S18`, `S19`, and `S23` in [Scenarios.md](./Scenarios.md) across **Domain 2 (`D2.2`: Application Boundary)** and **Domain 6 (`D6.2`: Prompt Revision & `D6.4`: Grounding)**—right-sizing cached full-context vs. Hybrid Retrieval-Augmented Generation (`RAG`), enforcing `"not found"` abstention, and combining `Files API` `Citations` with strict `JSON`.

---

## 1. The Big Picture (In Plain English)

When building a document Q&A assistant, two costly mistakes dominate: **over-engineering** a vector database for a 12-page handbook that fits in one cached prompt, or **under-filtering** 50,000 changing documents without Access Control List (`ACL`) pre-filters. `CCDV-F v1.1` tests **right-sizing retrieval**, **grounded `"not found"` abstention**, and **eval-driven prompt revision**.

**Everyday Analogy — Keeping a Pocket Manual on Your Desk vs. Using a Library Card Catalog:**
If your team references one 12-page HR handbook that changes once a quarter, you keep the entire booklet on your desk (`cached full-context`) so you never miss a footnote on page 11. If you work across 50,000 regional legal memos updated every 15 minutes with strict department clearance (`ACLs`), you use a searchable catalog (`Hybrid RAG + pre-filter ACLs`).

- **Domains Tested (`CCDV-F v1.1`):**
  - **Domain 2 (`20%`):** `D2.2` (Application boundary, `system` vs. `user` placement, Files API multi-format ingestion)
  - **Domain 6 (`15%`):** `D6.2` (Prompt revision from evals, zero/few-shot examples), `D6.4` (Grounding, `"not found"` abstention, full-context `<= 80K` vs. Hybrid `RAG`)

---

## 2. Core Terminology & Study-Guide Anchor

Before diving into the synthesis flow, review the foundational corpus thresholds, `system` vs. `user` placement rules, and `Files API` cloud-parity details in:
- [D2 Study Guide](../Domain-Study-Guides/D2-Applications-and-Integration.md) — `system` vs. `user` message roles, `cache_control`, and `Files API` (`1P` vs. Foundry/Bedrock/Vertex).
- [D6 Study Guide](../Domain-Study-Guides/D6-Prompt-and-Context-Engineering.md) — Full-context `<= 80K` vs. Hybrid `RAG` (`> 100K`), pre-filter `ACL`s, few-shot prompt revision, and 2-step `Citations` + `JSON`.
- [Quick-Reference.md](../Cheat-Sheets/Quick-Reference.md) & [Scenarios.md](./Scenarios.md) (`S18`, `S19`, `S23`).

---

## 3. How the System Works (Full-Context vs. Hybrid RAG Flow)

```mermaid
---
config:
  htmlLabels: false
  fontFamily: "Arial, sans-serif"
  flowchart:
    padding: 16
---
flowchart TD
    Corpus["Knowledge Corpus"] --> Size{"<= 80K tokens AND\nstable + no per-user ACLs?"}
    Size -->|"Yes"| Full["Full-Context Cached\n(<document> + cache_control)"]
    Size -->|"No (> 100K, rapid edits,\nor per-user ACLs)"| RAG["Hybrid RAG\n(BM25 + Vector + Rerank\n+ Pre-Filter ACLs)"]
    Full --> Cite["Require Section Citations\n+ 'not found' Abstention"]
    RAG --> Cite
    Cite --> NeedSpan{"Need span-level\nCitations API?"}
    NeedSpan -->|"Yes + Need JSON"| Two["2-Step Pipeline\n(Cite first, JSON second)"]
```

1. **Size and classify the corpus (`D6.4`):** Use **cached full-context** when the corpus is `<= 80K` tokens, stable, and shared; use **Hybrid `RAG` with pre-filter `ACL`s** when it exceeds `100K` tokens, updates rapidly, or requires per-user permissions (never fine-tune for factual Q&A or post-filter `ACL`s after generation).
2. **Place rules in `system` and documents in `user` (`D2.2`):** Keep grounding and `"not found"` rules in `system`; escape and wrap static documents in `<document id="...">` inside `user` behind `cache_control`.
3. **Separate `Citations` from strict `JSON` (`D6.4`):** When you need both span-level `citations={"enabled": True}` and `output_config.format`, run a **2-step pipeline** (cite first, extract `JSON` second).
4. **Revise prompts from eval failures (`D6.2`):** Start zero-shot; when boundary cases drift, add **2–5 realistic few-shot examples** (including `"not found"` abstentions) rather than tidy synthetic examples.

---

## 4. Scenario-Specific Code Delta: Cached Grounding & `Files API` Citations (`D2.2`, `D6.4`)

For full `RAG` pipelines and `output_config.format` schemas, see [D6 Study Guide](../Domain-Study-Guides/D6-Prompt-and-Context-Engineering.md). The scenario-specific delta below shows **XML-escaped cached `<document>` grounding** alongside **`1P` `Files API` `PDF` citations** (`1`-indexed pages; `0`-indexed character offsets for plain text):

```python
import html


def ask_cached_handbook(client, doc_id: str, handbook_text: str, question: str) -> str:
    """Ground answers in an escaped, cached <document> block with 'not found' abstention."""
    safe_doc = f'<document id="{html.escape(doc_id, quote=True)}">\n{html.escape(handbook_text, quote=True)}\n</document>'
    resp = client.messages.create(
        model="claude-haiku-5-5", max_tokens=1024,
        system="Answer ONLY from <document>. Cite section headers. Reply 'not found' if absent.",
        messages=[{"role": "user", "content": [
            {"type": "text", "text": safe_doc, "cache_control": {"type": "ephemeral"}},
            {"type": "text", "text": f"Question: {question}"},
        ]}],
    )
    return "".join(b.text for b in resp.content if b.type == "text")


def query_pdf_citations_1p(client, pdf_bytes: bytes, question: str):
    """Upload once via 1P Files API (rejected on Foundry) and query with span Citations."""
    uploaded = client.beta.files.upload(file=("handbook.pdf", pdf_bytes, "application/pdf"))
    return client.beta.messages.create(
        model="claude-haiku-5-5", max_tokens=1024, betas=["files-api-2025-04-14"],
        messages=[{"role": "user", "content": [
            {"type": "document", "source": {"type": "file", "file_id": uploaded.id}, "citations": {"enabled": True}},
            {"type": "text", "text": question},
        ]}],
    )
```

---

## 5. Cross-Domain Synthesis Practice Questions

For core scenarios on `<= 80K` full-context vs. Hybrid `RAG` (`S19`), structured-output + citations (`S18`), and `Files API` cloud parity (`S23`), see [Scenarios.md](./Scenarios.md). Try these cross-domain synthesis questions before peeking:

### Q1. Prompt Revision When Edge Cases Drift
An extraction prompt works well zero-shot on standard contracts, but fails on 4 recurring edge cases (such as amended addendums and missing dates) in your golden-set eval. What is the best `D6.2` + `D6.4` prompt revision?

- **A)** Add **2–5 realistic few-shot examples** demonstrating those exact edge cases and `"not found"` abstentions.
- **B)** Switch to `temperature=0.0` on `claude-sonnet-5-5`.
- **C)** Add 50 tidy synthetic examples to `system`.
- **D)** Remove `"not found"` so Claude always guesses a date.

<details>
<summary>Show Answer & Explanation</summary>

- **Domain & Main Topic:** `D6.2` & `D6.4` (Prompt Revision From Eval Failures & Abstention)
- **Why Correct (`A`):** Targeted, realistic few-shot examples directly teach boundary behavior and `"not found"` abstention on real-world quirks.
- **Why Other Options Are Incorrect:**
  - **B is wrong:** `temperature=0.0` returns `HTTP 400` on `4.7+`/`5.x`.
  - **C is wrong:** Tidy synthetic examples bloat tokens and hide real-world quirks.
  - **D is wrong:** Removing `"not found"` increases hallucination.
- **When to Pick Which (Exam Hint):** Use **2–5 realistic few-shot edge cases** (including abstentions) when zero-shot prompts drift on boundary cases.

</details>

---

### Q2. Multi-Cloud `PDF` Grounding With Span Citations and Strict `JSON`
A compliance team migrating from the `1P` Anthropic API to Azure Foundry needs to query `PDF` handbooks, return span-level `Citations`, and store the final result as strict `JSON` via `output_config.format`. Passing `file_id` with both `citations={"enabled": True}` and `output_config.format` in one call fails. What fixes both issues?

- **A)** Replace `file_id` (`Files API`) with inline base64 `document` blocks (or Blob/object storage) for Foundry parity, and split into a **2-step pipeline** (cite first, then extract `JSON`).
- **B)** Keep `Files API` `file_id` and retry with exponential backoff on Foundry.
- **C)** Fine-tune `claude-sonnet-5-5` on the `PDF`s so neither `Citations` nor `output_config.format` is needed.
- **D)** Move the `PDF` bytes into `system` and keep `citations` + `output_config.format` in one call.

<details>
<summary>Show Answer & Explanation</summary>

- **Domain & Main Topic:** `D2.2` & `D6.4` (`Files API` Cloud Parity & 2-Step `Citations` + `JSON` Pipeline)
- **Why Correct (`A`):** `Files API` (`file_id`) is `1P`-only and rejected on Foundry/Bedrock/Vertex, so multi-cloud workloads use inline base64 or cloud-native storage. Additionally, `citations={"enabled": True}` cannot be combined with `output_config.format` in a single request and requires a 2-step cite-then-JSON pipeline.
- **Why Other Options Are Incorrect:**
  - **B is wrong:** `400` unsupported-feature errors on Foundry never succeed on retry.
  - **C is wrong:** Fine-tuning does not provide verifiable span citations or schema-enforced `JSON`.
  - **D is wrong:** Moving documents to `system` does not resolve the `citations` + `output_config.format` conflict or `Files API` unavailability on Foundry.
- **When to Pick Which (Exam Hint):** Use **inline/cloud-storage documents** for Foundry/Bedrock/Vertex parity, and split **`Citations` + `output_config.format`** into 2 calls.

</details>

---

## 6. Self-Check & Exam-Day Memory Hook

- **Corpus Sizing & `ACL`s (`D6.4`):** Cache full-context (`<document>` + `cache_control`) at `<= 80K` stable tokens; use Hybrid `RAG` with **pre-filter** `ACL`s above `100K` or on rapid churn; never fine-tune for factual Q&A.
- **Boundary, Citations & Revision (`D2.2`, `D6.2`, `D6.4`):** Keep rules in `system` and documents in `user`, require `"not found"` abstention, split `Citations` + `output_config.format` into 2 steps, and revise failing prompts with `2–5` realistic few-shot edge cases.
