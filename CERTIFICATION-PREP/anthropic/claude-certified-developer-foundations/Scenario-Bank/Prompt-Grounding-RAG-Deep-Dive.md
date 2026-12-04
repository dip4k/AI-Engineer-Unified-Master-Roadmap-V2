# 📚 Deep-Dive Scenario: Prompt Revision, Grounding & Full-Context vs. RAG (`CCDV-F v1.1`)

> 🔗 **Cross-Domain Synthesis:** Unifies `S19` (`D6.4`) in [`Scenarios.md`](./Scenarios.md) with **Domain 2 (`D2.2`: Application Boundary)** and **Domain 6 (`D6.2`: Prompt Revision & `D6.4`: Grounding)**—deciding when to cache the full corpus vs. build Hybrid Retrieval-Augmented Generation (`RAG`), how to enforce `"not found"` abstention, and how to revise failing prompts systematically with Python 3.12+ examples.

---

## 1. The Big Picture (In Plain English)

When building a document Q&A assistant, two costly mistakes dominate: (1) spinning up a complex vector database and reranker for a 12-page handbook that easily fits in a single cached prompt, or (2) stuffing 50,000 rapidly changing documents into context instead of using Hybrid `RAG` with access-control pre-filters. On `CCDV-F v1.1`, you are tested on **right-sizing the retrieval architecture**, **enforcing grounded `"not found"` abstention**, and **revising prompts from evaluation failures**.

**Everyday Analogy — Keeping a Pocket Manual on Your Desk vs. Using a Library Card Catalog:**
If your team references one 12-page HR handbook that changes once a quarter, you keep the entire booklet on your desk (`cached full-context`) so you never miss a footnote on page 11. If you work across 50,000 regional legal memos updated every 15 minutes with strict department clearance (`ACLs`), you use a searchable catalog (`Hybrid RAG + pre-filter ACLs`).

- **Domains Tested (`CCDV-F v1.1`):**
  - **Domain 2 (`20%`):** `D2.2` (Application boundary, `system` vs. `user` placement, Files API multi-format ingestion)
  - **Domain 6 (`15%`):** `D6.2` (Prompt revision from evals, zero/few-shot examples), `D6.4` (Grounding, `"not found"` abstention, full-context `<= 80K` vs. Hybrid `RAG`)

### Top 3 `CCDV-F v1.1` Mistakes to Watch Out For
1. **Building a vector database for a `<= 80K`-token static corpus:** Chunking splits cross-section exceptions and adds unnecessary infrastructure cost when cached full-context gives holistic reasoning at `0.1x`/`0.05x` read cost.
2. **Fine-tuning a model on company documents for factual Q&A:** Fine-tuning teaches style and output format, **not** reliable verbatim factual recall or `"not found"` abstention—and goes stale on every policy update.
3. **Applying `RAG` Access Control Lists (`ACLs`) *after* generation (post-filtering):** Always apply document `ACL`s as **pre-filters** before chunks ever enter Claude's context.

---

## 2. Key Terms Explained Simply (Focused on Real Use Cases)

| Term | Plain-English Meaning | Why It Matters in Production |
|---|---|---|
| **Cached Full-Context (`<= 80K`)** | Putting the entire stable document inside `<document>` tags behind a `cache_control` breakpoint instead of chunking it. | Preserves cross-page exceptions and footnotes while cutting repeat input token cost by up to `90%`. |
| **Hybrid `RAG` (`BM25` + Vector + Rerank)** | Combining keyword search (`BM25`) with semantic vector search and a reranker for large or fast-changing corpora (`> 100K` tokens). | Scales to millions of documents, supports live updates, and catches exact part numbers or legal codes that pure vector search misses. |
| **Pre-Filter `ACL`s** | Filtering search candidates by user permissions *before* retrieval/generation, never after Claude has already read restricted text. | Prevents data leaks across departments or tenants even if a user tries prompt injection. |
| **`"not found"` Abstention** | Explicitly instructing Claude to reply `"not found"` when the provided `<document>` blocks lack evidence for an answer. | Eliminates plausible-sounding hallucinations on missing policies or out-of-scope questions. |
| **Escaped `<document>` XML Tags** | Wrapping untrusted or external documents in `<document id="...">` tags after `html.escape()` so document text cannot break out of XML boundaries. | Separates trusted `system` rules from untrusted `user` data cleanly. |
| **Files API (`client.beta.files.upload`)** | Uploading a large Portable Document Format (`PDF`) once on the first-party (`1P`) Anthropic API and referencing it by `file_id` across turns. | Avoids re-uploading multi-megabyte `PDF`s every turn (note: rejected with `HTTP 400` on Microsoft Foundry). |
| **Citations API (`citations={"enabled": True}`)** | Returns verified character/page spans (`1`-indexed for `PDF`, `0`-indexed for plain text) linking answers back to source documents. | Gives auditors clickable proof, though it cannot be combined with `output_config.format` in a single API call. |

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

### Step-by-Step Walkthrough of Grounded Q&A Design
1. **Size and classify the corpus (`D6.4`):** If the corpus is `<= 80K` tokens, changes infrequently, and has no per-user `ACL`s, use **cached full-context**. If it is `> 100K` tokens, updates frequently, or requires per-user `ACL`s, use **Hybrid `RAG` with pre-filter `ACL`s**.
2. **Place rules in `system` and documents in `user` (`D2.2`):** Keep instructions and `"not found"` rules in `system`; escape and wrap documents in `<document id="...">` inside `user` behind `cache_control`.
3. **Use Citations + JSON safely (`D6.4`):** If you need both span-level `citations={"enabled": True}` and strict `JSON` (`output_config.format`), split into a **2-step pipeline** (cite first, extract `JSON` second).
4. **Revise prompts from eval failures (`D6.2`):** Start zero-shot; when edge cases drift, add **2–5 realistic few-shot examples** (including `"not found"` abstentions) rather than tidy synthetic examples.

---

## 4. Usage Flow 1: Cached Full-Context Grounded Q&A (`D6.4`, `D2.2`)

**Use Case:** An internal HR assistant answers employee questions over a 12-page (`8,000`-token) quarterly handbook, citing section headers and returning `"not found"` when a policy is absent.

### Complete Python 3.12+ Implementation

```python
import html
from anthropic import Anthropic


def ask_handbook_grounded(
    client: Anthropic,
    doc_id: str,
    handbook_text: str,
    employee_question: str,
) -> str:
    """Answer strictly from a cached <document> block with 'not found' abstention."""
    safe_doc = (
        f'<document id="{html.escape(doc_id, quote=True)}">\n'
        f"{html.escape(handbook_text, quote=True)}\n"
        "</document>"
    )

    response = client.messages.create(
        model="claude-sonnet-5-5",
        max_tokens=1024,
        system=(
            "Answer ONLY using the provided <document> tags. "
            "Cite the exact section header for every claim. "
            "If the document does not contain the answer, reply exactly: not found."
        ),
        messages=[
            {
                "role": "user",
                "content": [
                    {
                        "type": "text",
                        "text": safe_doc,
                        "cache_control": {"type": "ephemeral"},
                    },
                    {
                        "type": "text",
                        "text": f"Question: {employee_question}",
                    },
                ],
            }
        ],
    )
    return "".join(b.text for b in response.content if b.type == "text")
```

---

## 5. Usage Flow 2: `PDF` Reuse via Files API & Span-Level Citations (`D2.2`, `D6.4`)

**Use Case:** A compliance reviewer uploads a large `PDF` once on the `1P` Anthropic API (`client.beta.files.upload`) and asks grounded questions with span-level `citations={"enabled": True}`.

```python
from anthropic import Anthropic


def query_uploaded_pdf_with_citations(client: Anthropic, pdf_bytes: bytes, question: str) -> list[dict]:
    """Upload a PDF once via Files API and query with span-level Citations."""
    uploaded = client.beta.files.upload(file=("handbook.pdf", pdf_bytes, "application/pdf"))

    response = client.beta.messages.create(
        model="claude-sonnet-5-5",
        max_tokens=1024,
        betas=["files-api-2025-04-14"],
        messages=[
            {
                "role": "user",
                "content": [
                    {
                        "type": "document",
                        "source": {"type": "file", "file_id": uploaded.id},
                        "citations": {"enabled": True},
                    },
                    {"type": "text", "text": question},
                ],
            }
        ],
    )
    return [
        {"text": b.text, "citations": getattr(b, "citations", [])}
        for b in response.content
        if b.type == "text"
    ]
```

**Sample Step 1 Citations response (`PDF` pages are `1`-indexed; plain-text character offsets are `0`-indexed):**
```json
{
  "stop_reason": "end_turn",
  "content": [
    {
      "type": "text",
      "text": "Waived after 12 months.",
      "citations": [
        {"type": "page_location", "start_page_number": 4, "end_page_number": 5}
      ]
    }
  ]
}
```

---

## 6. Decision Tree: Spotting the Exam Trap Fast

```mermaid
---
config:
  htmlLabels: false
  fontFamily: "Arial, sans-serif"
  flowchart:
    padding: 16
---
flowchart TD
    Q{"What grounding or prompt\nbug appears in the stem?"} -->|"Vector DB proposed for\n8K-token static handbook"| S1["D6.4: Use cached full-context\n(<document> + cache_control)"]
    Q -->|"Team proposes fine-tuning\nfor factual policy Q&A"| S2["D6.4: Never fine-tune for\nfacts; use caching or RAG"]
    Q -->|"RAG filters user ACLs\nafter generation"| S3["D6.4: Apply ACLs as\npre-filters before retrieval"]
    Q -->|"Model guesses when answer\nis missing from source"| S4["D6.4: Add 'not found'\nabstention + few-shot cases"]
    Q -->|"400 when combining\ncitations and output_config"| S5["D6.4: Split into 2-step\ncite-then-JSON pipeline"]
```

---

## 7. Practice Questions (Try Before Peeking!)

### Q1. 12-Page Quarterly HR Handbook Q&A
An internal HR assistant answers questions over a 12-page (`8,000`-token) handbook updated once per quarter. Answers must cite exact section headers and return `"not found"` when a policy is absent. What is the best architecture?

- **A)** Build a `BM25` + vector `RAG` pipeline with `500`-token chunks and a reranker.
- **B)** Supply the full `8,000`-token handbook inside `<document>` tags behind a `cache_control` breakpoint, requiring section citations and `"not found"` abstention.
- **C)** Fine-tune `claude-sonnet-5-5` every quarter on the handbook.
- **D)** Omit the handbook and rely on pretraining knowledge.

<details>
<summary>Show Answer & Explanation</summary>

- **Domain & Main Topic:** `D6.4` (Grounding and Source Citation)
- **Why Correct (`B`):** At `8,000` tokens (`<= 80K`) and quarterly updates with no per-user `ACL`s, cached full-context preserves cross-section policy exceptions, eliminates chunking bugs, and cuts repeat input cost via prompt caching.
- **Why Other Options Are Incorrect:**
  - **A is wrong:** Unnecessary infrastructure that risks splitting policy exceptions across `500`-token chunks.
  - **C is wrong:** Fine-tuning does not guarantee verbatim grounding or `"not found"` abstention.
  - **D is wrong:** Private company policies are not in pretraining weights.
- **When to Pick Which (Exam Hint):** Choose **cached full-context** when the corpus is `<= 80K` tokens, stable, and shared; choose **Hybrid `RAG` with pre-filter `ACL`s** when it exceeds `100K` tokens, updates rapidly, or requires per-user permissions.

</details>

---

### Q2. Multi-Tenant Legal Memo Search With Per-User `ACL`s
A legal assistant searches `50,000` regional memos (`40M` tokens) updated every 15 minutes, where associates may only see memos for their assigned region. An engineer proposes retrieving top-10 chunks globally and asking Claude in the `system` prompt to hide unauthorized regions. Why is that wrong?

- **A)** Post-generation filtering leaks restricted memos into Claude's context; `ACL`s must be applied as **pre-filters** before retrieval in a Hybrid `RAG` pipeline.
- **B)** `50,000` memos should be stuffed into a single `1M`-token prompt.
- **C)** `BM25` cannot be combined with vector search.
- **D)** Fine-tuning enforces regional `ACL`s deterministically.

<details>
<summary>Show Answer & Explanation</summary>

- **Domain & Main Topic:** `D6.4` & `D2.2` (Hybrid `RAG` & Pre-Filter `ACL`s)
- **Why Correct (`A`):** Access Control Lists must filter candidate chunks *before* they enter Claude's context so unauthorized data can never be surfaced or leaked via prompt injection.
- **Why Other Options Are Incorrect:**
  - **B is wrong:** `40M` tokens cannot fit in a `1M`-token window and updates every 15 minutes.
  - **C is wrong:** `BM25` + vector + reranking (Hybrid `RAG`) is the standard pattern for large corpora.
  - **D is wrong:** Fine-tuning does not enforce per-user `ACL`s.
- **When to Pick Which (Exam Hint):** Always enforce `ACL`s as **pre-retrieval filters** in the search layer, never as prompt instructions.

</details>

---

### Q3. Prompt Revision When Edge Cases Drift
An extraction prompt works well zero-shot on standard contracts, but fails on 4 recurring edge cases (such as amended addendums and missing dates) in your golden-set eval. What is the best `D6.2` prompt revision?

- **A)** Add **2–5 realistic few-shot examples** demonstrating those exact edge cases and `"not found"` abstentions.
- **B)** Switch to `temperature=0.0` on `claude-sonnet-5-5`.
- **C)** Add 50 tidy synthetic examples to `system`.
- **D)** Remove `"not found"` so Claude always guesses a date.

<details>
<summary>Show Answer & Explanation</summary>

- **Domain & Main Topic:** `D6.2` (Prompt Revision From Eval Failures)
- **Why Correct (`A`):** Targeted, realistic few-shot examples directly teach boundary behavior and abstention on real-world quirks.
- **Why Other Options Are Incorrect:**
  - **B is wrong:** `temperature=0.0` returns `HTTP 400` on `4.7+`/`5.x`.
  - **C is wrong:** Tidy synthetic examples bloat tokens and hide real-world quirks.
  - **D is wrong:** Removing `"not found"` increases hallucination.
- **When to Pick Which (Exam Hint):** Use **2–5 realistic few-shot edge cases** (including abstentions) when zero-shot prompts drift on boundary cases.

</details>

---

## 8. Self-Check & Exam-Day Memory Hook

- [ ] I know when cached full-context (`<= 80K`) beats Hybrid `RAG` (`> 100K`, rapid churn, per-user `ACL`s).
- [ ] I enforce `"not found"` abstention, escaped `<document>` tags, and pre-filter `ACL`s.
- [ ] I use realistic few-shot edge cases (not tidy synthetic ones) when revising failing prompts, and split Citations + `output_config.format` into a 2-step pipeline.

**Exam-Day Memory Hook:** *"Use cached full-context for stable corpora at or below `80K` tokens, switch to Hybrid `RAG` with pre-retrieval `ACL` filtering above `100K` tokens, never fine-tune for factual knowledge, and always allow a `'not found'` abstention."*
