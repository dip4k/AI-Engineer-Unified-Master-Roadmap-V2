# 📚 Deep-Dive Scenario: Prompt Revision, Grounding & Full-Context vs. RAG (`CCDV-F v1.1`)

> 🔗 **Cross-Domain Synthesis:** Unifies `S19` (`D6.4`) with **Domain 2 (`D2.2`: Application Boundary)** and **Domain 6 (`D6.2`: Prompt Revision & `D6.4`: Grounding)**—deciding when to cache the full corpus vs. build Hybrid RAG, how to enforce `"not found"` abstention, and how to revise failing prompts systematically.

---

## 1. The Big Picture (In Plain English)

When building a document Q&A assistant, two costly mistakes dominate: (1) spinning up a complex vector database + reranker for a 12-page handbook that easily fits in a cached prompt, or (2) stuffing 50,000 changing documents into context instead of using Hybrid RAG with access-control filters. `CCDV-F v1.1` tests **right-sizing the retrieval architecture** and **revising prompts from eval failures**.

**Everyday Analogy — Keeping a Pocket Manual on Your Desk vs. Using a Library Card Catalog:**
If your team references one 12-page HR handbook that changes once a quarter, you keep the whole booklet on your desk (`cached full-context`) so you never miss a footnote on page 11. If you work across 50,000 regional legal memos updated every 15 minutes with strict department clearance (`ACLs`), you use a searchable catalog (`Hybrid RAG + pre-filter ACLs`).

- **Domains Tested (`CCDV-F v1.1`):**
  - **Domain 2 (`20%`):** `D2.2` (Application boundary, system vs. user surface behavior, Files API multi-format ingestion)
  - **Domain 6 (`15%`):** `D6.2` (Prompt revision from evals, system vs. user placement, zero/few-shot examples), `D6.4` (Grounding, `"not found"` abstention, full-context `<= 80K` vs. Hybrid RAG)

### Top 3 `CCDV-F v1.1` Mistakes to Watch Out For
1. **Building a vector DB for a `<= 80K`-token static corpus:** Chunking splits cross-section exceptions and adds unnecessary infra cost when cached full-context gives holistic reasoning at `0.1x`/`0.05x` read cost.
2. **Fine-tuning a model on company docs for factual Q&A:** Fine-tuning teaches style/format, **not** reliable verbatim factual recall or `"not found"` abstention—and goes stale on every policy update.
3. **Applying RAG ACLs *after* generation (post-filtering):** Always apply document Access Control Lists (`ACLs`) as **pre-filters** before chunks ever enter Claude's context.

---

## 2. Full-Context vs. Hybrid RAG Decision Flow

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

---

## 3. Core Design Rules (`D2.2`, `D6.2`, `D6.4`)

1. **Place stable rules in `system`, escaped `<document>` blocks in `user`:**
   Keep role, output contract, and `"not found"` abstention rules in `system`. Wrap retrieved or full documents in escaped `<document id="...">` XML tags inside `user` (behind a `cache_control` breakpoint when shared across requests):
   ```python
   import html
   safe_doc = f'<document id="{html.escape(doc_id, quote=True)}">\n{html.escape(text, quote=True)}\n</document>'
   ```
2. **Revise prompts using regression-eval evidence (`D6.2`):**
   - Use **zero-shot** with crisp criteria when rules are straightforward.
   - Add **2–5 realistic few-shot examples** (including edge cases and `"not found"` abstentions) when format or boundary behavior drifts—avoid tidy synthetic examples that hide real-world quirks.
3. **Use Vision & Files API (`beta.files`) cleanly for PDFs/images (`D2.1`, `D2.2`):**
   Pass images as `{"type": "image", "source": {"type": "base64", ...}}` or upload large PDFs once via `client.beta.files.upload()` and reference by `file_id` across turns on `1P` Anthropic API (note: Files API is rejected with `400` on Microsoft Foundry):
   ```python
   uploaded = client.beta.files.upload(file=("handbook.pdf", pdf_bytes, "application/pdf"))
   # Reference uploaded.id in document content blocks across turns without re-uploading
   ```
4. **Enforce grounding and `"not found"` abstention (`D6.4`):**
   Instruct Claude to answer *only* from `<document>` blocks, cite `doc_id` / section headers, and return `"not found"` when evidence is absent. Remember: if you enable `citations={"enabled": True}`, you cannot combine it with `output_config.format` in the same call.
   ```json
   // Sample Step 1 Citations response (PDF pages are 1-indexed; plain-text char offsets are 0-indexed):
   {"stop_reason": "end_turn", "content": [{"type": "text", "text": "Waived after 12 months.", "citations": [{"type": "page_location", "start_page_number": 4, "end_page_number": 5}]}]}
   ```

---

## 4. Practice Questions (Try Before Peeking!)

### Q1. 12-Page Quarterly HR Handbook Q&A
An internal HR assistant answers questions over a 12-page (`8,000`-token) handbook updated once per quarter. Answers must cite exact section headers and return `"not found"` when a policy is absent. What is the best architecture?

- **A)** Build a `BM25` + vector RAG pipeline with `500`-token chunks and a reranker.
- **B)** Supply the full `8,000`-token handbook inside `<document>` tags behind a `cache_control` breakpoint, requiring section citations and `"not found"` abstention.
- **C)** Fine-tune `claude-sonnet-5-5` every quarter on the handbook.
- **D)** Omit the handbook and rely on pretraining knowledge.

<details>
<summary>Show Answer & Explanation</summary>

- **Domain & Main Topic:** `D6.4` (Grounding and Source Citation)
- **Why Correct (`B`):** At `8,000` tokens (`<= 80K`) and quarterly updates with no per-user ACLs, cached full-context preserves cross-section policy exceptions, eliminates chunking bugs, and cuts repeat input cost via prompt caching.
- **Why Other Options Are Incorrect:**
  - **A is wrong:** Unnecessary infrastructure that risks splitting policy exceptions across `500`-token chunks.
  - **C is wrong:** Fine-tuning does not guarantee verbatim grounding or `"not found"` abstention.
  - **D is wrong:** Private company policies are not in pretraining weights.
- **When to Pick Which (Exam Hint):** Choose **cached full-context** when the corpus is `<= 80K` tokens, stable, and shared; choose **Hybrid RAG with pre-filter ACLs** when it exceeds `100K` tokens, updates rapidly, or requires per-user permissions.

</details>

---

## 5. Self-Check & Exam-Day Memory Hook

- [ ] I know when cached full-context (`<= 80K`) beats Hybrid RAG (`> 100K`, rapid churn, per-user ACLs).
- [ ] I enforce `"not found"` abstention, escaped `<document>` tags, and pre-filter ACLs.
- [ ] I use realistic few-shot edge cases (not tidy synthetic ones) when revising failing prompts.

**Exam-Day Memory Hook:** *"Use cached full-context for stable corpora at or below `80K` tokens, switch to Hybrid RAG with pre-retrieval `ACL` filtering above `100K` tokens, never fine-tune for factual knowledge, and always allow a `'not found'` abstention."*
