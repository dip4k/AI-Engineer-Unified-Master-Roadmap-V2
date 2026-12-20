# Retrieval and Knowledge Grounding at Scale — Cross-Domain Deep Dive (`D2.4`, `D4.1`, `D5.1`)

> **Exam Context:** This deep-dive guide supports the **Claude Certified Developer – Professional (`CCDV-P` v1.0, effective November 2026)** examination: 70 items (60 scored and 10 unscored), 120 minutes, 720 out of 1000 passing score, and $175 USD across 8 weighted domains (`D1` 17%, `D2` 20%, `D3` 12%, `D4` 10%, `D5` 12%, `D6` 8%, `D7` 11%, `D8` 10%; 25 named skills). It focuses on **`D2.4` (Retrieval and Knowledge Grounding at Scale)** and connects directly to **`D4.1` (Failure Localization in Multi-Stage Pipelines)** and **`D5.1` (Automated Evaluation Engineering)**.
>
> **Companion Guides:** Return to [D2: Production Integration and Reliability](../Domain-Study-Guides/D2-Production-Integration-Reliability.md), [D4: Advanced Debugging and Incident Response](../Domain-Study-Guides/D4-Advanced-Debugging-Incident-Response.md), [D5: Evaluation Engineering and QA](../Domain-Study-Guides/D5-Evaluation-Engineering-QA.md), or the [Scenario Bank](./Scenarios.md) for broader domain coverage and timed multi-constraint cases.

---

## 1. Why This Matters (And an Everyday Analogy)

A Large Language Model (LLM) is fluent, confident, and eager to answer every question you ask—even when it has never seen your company's internal policies, last week's pricing sheet, or the exact contract clause a customer signed. Without reliable **retrieval** (finding the right evidence) and **grounding** (tying every claim in the answer back to verified evidence), a production assistant will eventually blend outdated memories with plausible-sounding guesses. In regulated industries such as finance, healthcare, and legal operations, a single confident guess can become a compliance incident.

Think of the difference between two ways a researcher works at a physical library:

- **The Unprepared Desk (Naive Prompting):** You ask a researcher to answer a policy question purely from memory. They might sound articulate, yet they cannot prove which edition of the handbook they remember.
- **The Open-Book Reference Desk (Cached Full-Context):** For a small, stable handbook—say, a 150-page policy manual that rarely changes—the librarian simply keeps the whole manual open on the desk. Reading it from cover to cover with bookmarks is fast, thorough, and avoids missing cross-references.
- **The Indexed Card Catalog Plus Librarian Verification (Hybrid Retrieval-Augmented Generation, or Hybrid RAG):** For a 500,000-document archive that changes hourly and restricts some shelves to specific departments, nobody can keep every book open on one desk. Instead, the librarian first checks your badge at the locked shelf (**Access Control List, or ACL, pre-filtering**), pulls candidate folders using both exact catalog numbers and topic headings (**hybrid search**), skims the top folders carefully to pick the best five pages (**reranking**), and stamps every answer with the exact book, page, and date (**grounded citation**). If a shelf is locked or the catalog system is temporarily offline, the librarian tells you explicitly rather than making up a summary.

That progression—from deciding *whether* you need a search index at all, to retrieving and verifying evidence safely, to proving which stage broke when an answer goes wrong—is the core of `D2.4`, `D4.1`, and `D5.1`.

---

## 2. Choosing the Right Architecture: Cached Full-Context, Agentic Search, or Hybrid RAG

Before building a vector database, senior engineers ask a simpler question: **does this workload actually need a pre-built Retrieval-Augmented Generation (RAG) pipeline?** Over-engineering a small corpus adds moving parts, chunking bugs, and synchronization lag that you could avoid entirely. Under-engineering a huge, fast-changing corpus causes missed evidence, blown latency budgets, or cross-tenant data leaks.

The decision flowchart below gives you a reliable starting point for choosing between the three major patterns.

```mermaid
---
config:
  htmlLabels: false
  fontFamily: "Arial, sans-serif"
  flowchart:
    padding: 16
---
flowchart TD
  Start["Incoming Knowledge\nQuery"] --> Q1{"Fits in prompt\ncache window?"}
  Q1 -- "Yes" --> Q2{"Low change rate,\nshared ACLs?"}
  Q2 -- "Small & stable" --> CFC["Cached Full-Context\n(Best for small,\nstable corpora)"]
  Q2 -- "Large or per-user" --> Q3{"Multi-step lookup\nor fresh files?"}
  Q1 -- "No" --> Q3
  Q3 -- "Dynamic / low vol" --> AS["Agentic Search\n(Tool-driven grep,\nfile read, verify)"]
  Q3 -- "High QPS / strict\nSLA" --> HR["Hybrid RAG Pipeline\n(ACL filter, BM25,\nvector, rerank)"]
```

Each architecture excels under different constraints. The table below compares them across the four axes exam questions test most often: corpus size, freshness, per-user Access Control Lists (ACLs), and latency.

| Dimension | Cached Full-Context | Agentic Search | Hybrid RAG Pipeline |
|---|---|---|---|
| **Ideal Corpus Size** | Small to medium corpora that fit comfortably inside the model context window and respect prompt caching floors (512, 1,024, 2,048, or 4,096 tokens depending on model family). | Medium corpora or live repositories where exact structure matters and only a few files are relevant per request. | Large or enterprise-scale corpora (tens of thousands to tens of millions of documents) that exceed any practical prompt window. |
| **Freshness** | Best for stable documents updated daily or weekly; frequent edits constantly invalidate cached prefixes. | Strongest for live, fast-changing sources such as active codebases, wikis, or incident logs because tools read the source directly. | Strong when backed by incremental indexing pipelines; carries a brief ingestion delay between source edit and index visibility. |
| **Per-User ACLs** | Poor fit for highly personalized ACLs because every unique user document set creates a separate cache prefix and ruins cache hit rates. | Good when tools execute under the caller's identity and respect live repository or Application Programming Interface (API) permissions. | Best for strict multi-tenant scale when ACL tags are applied as a hard **pre-filter** inside the search index before scoring. |
| **Latency & Cost Profile** | Lowest complexity and strong cache read savings on repeated queries, though watch context pricing cliffs (for example, Haiku 5.5 above 100,000 tokens incurs a 5x pricing cliff). | Higher variable latency because the model performs multiple tool-call turns (`grep`, directory listing, file read) to follow clues. | Predictable, low tail latency at high Queries Per Second (QPS) because retrieval runs in parallel in tens to hundreds of milliseconds. |
| **Primary Failure Mode** | Paying cache-write overhead on volatile text or leaking sensitive documents across shared cache prefixes. | Runaway tool loops, slow time-to-first-token, or stopping early after seeing only the first plausible file. | Chunking loss, stale embeddings, ACL over-filtering, or reranker truncation before the model ever sees the answer. |

*Transition:* Once your corpus size, query volume, or strict ACL requirements point you toward a **Hybrid RAG Pipeline**, the next challenge is designing each stage so evidence survives from raw document ingestion all the way to the final answer.

---

## 3. Inside the Production Multi-Stage RAG Pipeline

A naive "split every PDF into 500-word blocks, embed them, grab the top 5 vector matches, and paste them into the prompt" demo works nicely on ten sample files. It fails reliably in production because exact product codes disappear in vector space, tables split across chunk boundaries, unauthorized documents slip into candidate lists, and good passages sit buried at rank 14.

The production pipeline below isolates each responsibility so you can measure, tune, and debug it independently.

```mermaid
---
config:
  htmlLabels: false
  fontFamily: "Arial, sans-serif"
  flowchart:
    padding: 16
---
flowchart TD
  Ingest["1. Structure-Aware\nChunking & Metadata"] -->|"Versioned index"| ACL["2. Pre-Retrieval\nACL Security Filter"]
  ACL -->|"Authorized docs"| Dual["3. Hybrid Search\nBM25 + Dense Vector"]
  Dual -->|"Top 50 each"| RRF["4. Reciprocal Rank\nFusion (RRF)"]
  RRF -->|"Merged top 20"| Rerank["5. Cross-Encoder\nReranker Top-N"]
  Rerank -->|"Hits found"| Cite["6. Grounded Answer\nwith Citations API"]
  Rerank -->|"Empty or timeout"| Abstain["Coverage Note or\n'Not Found' Abstain"]
  Cite -->|"JSON needed"| Extract["7. Optional Extract\n(output_config.format)"]
```

### 3.1 Chunking Strategies That Preserve Meaning

Chunking splits long documents into searchable units. If a chunk is too large, irrelevant text dilutes the embedding vector and wastes prompt tokens. If a chunk is too small, a sentence like "It expires after 30 days" loses its subject ("the trial license") and becomes unretrievable.

- **Fixed-size with overlap:** Simple character or token windows (for example, 400 tokens with a 60-token overlap) are cheap to build and prevent abrupt cuts at sentence edges, though they still split tables and legal clauses carelessly.
- **Structure-aware (recursive/heading-aware) chunking:** Split on document structure first—Markdown headings, Hypertext Markup Language (HTML) sections, or Portable Document Format (PDF) page breaks—and attach the parent heading trail (for example, `Security Policy > Access Control > Key Rotation`) to every child chunk.
- **Parent-child (small-to-big) indexing:** Index small, focused child chunks so matching is sharp, yet return the surrounding parent section to the generator so the model reads full context, conditions, and exceptions.
- **Contextual enrichment:** Prepend a concise, generated 1–2 sentence context header explaining where the chunk sits in the document before generating both lexical and vector representations.

### 3.2 Preventing Embedding Drift on Re-Index

Embeddings are coordinates in a geometric space learned by a specific model version. **Embedding drift** happens when you upgrade your embedding model (or change normalization settings) and mix new vectors with old vectors in the same index. Two identical paragraphs encoded by different model versions point in completely different directions, so cosine similarity silently degrades into random noise.

To prevent silent corruption during re-indexing:

1. **Tag every vector** with an `embedding_model_version`, `chunker_version`, and `index_generation`.
2. **Build a shadow index** offline using the new embedding model while production traffic continues reading the current index.
3. **Run an offline retrieval evaluation** (comparing `Recall@K` and Normalized Discounted Cumulative Gain (`nDCG@K`)) against your golden query set to confirm the new index matches or beats the baseline.
4. **Perform an atomic alias swap** so production queries switch instantaneously from `docs_v1` to `docs_v2`, keeping `docs_v1` warm for instant rollback.

### 3.3 Hybrid Search: Best Matching 25 (BM25) Plus Dense Vectors Plus Reciprocal Rank Fusion (RRF)

Neither keyword search nor vector search wins alone:

- **Sparse lexical search (`BM25`):** Best Matching 25 scores exact term overlap, rare words, and inverse document frequency. It excels at error codes (`ERR-4091`), part numbers (`SKU-8842-B`), acronyms, and exact legal clause identifiers that dense embeddings often smooth away.
- **Dense vector search:** Encodes semantic meaning so a query for "how do I reset my login?" matches a document titled "Password Recovery Procedure" even with zero overlapping words.

Because raw `BM25` scores (unbounded positive floats) and cosine similarity scores (bounded between `-1` and `1`) live on incompatible scales, you should not naively add them together. **Reciprocal Rank Fusion (RRF)** solves this cleanly by combining **ranks** instead of raw scores:

$$\text{RRF}(d) = \sum_{r \in R} \frac{1}{k + \text{rank}_r(d)}$$

Here, $k$ is a smoothing constant (commonly `60`) that prevents a document ranked `#1` in only one list from overwhelmingly dominating a document ranked `#4` in both lists. A document that appears near the top of *both* `BM25` and dense vector results naturally rises to the top.

### 3.4 Cross-Encoder Reranking

A **bi-encoder** embeds the query and each document separately so you can search millions of chunks quickly. Because the query and document never attend to each other token by token, bi-encoders miss subtle negation ("not covered by warranty") and exact relational constraints.

A **cross-encoder reranker** takes the merged candidate list (typically top 20–50 chunks from RRF) and scores each `(query, chunk)` pair together through full cross-attention. That interaction is far more accurate, yet too slow to run across an entire corpus. Running it only on the top 20–50 candidates keeps latency tight while promoting the truly relevant top 5–8 chunks into the prompt.

### 3.5 Python 3.12+ Reference: Pre-Filtered RRF Fusion and Grounded Retrieval Envelope

The minimal, standard-library Python snippet below demonstrates three production habits in one place: hard ACL pre-filtering before scoring, scale-independent RRF fusion, and an explicit retrieval envelope that separates an empty result (`isError: False`) from a backend outage (`isError: True`).

```python
from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Chunk:
    chunk_id: str
    tenant_id: str
    allowed_groups: frozenset[str]
    source_date: str
    text: str


def acl_prefilter(
    chunks: list[Chunk],
    tenant_id: str,
    user_groups: frozenset[str],
) -> list[Chunk]:
    """Filter strictly BEFORE scoring so unauthorized text never enters ranking."""
    return [
        c for c in chunks
        if c.tenant_id == tenant_id and bool(c.allowed_groups & user_groups)
    ]


def reciprocal_rank_fusion(
    ranked_lists: list[list[str]],
    k: int = 60,
    top_n: int = 5,
) -> list[tuple[str, float]]:
    """Fuse BM25 and dense vector ID lists by rank without needing score calibration."""
    scores: dict[str, float] = {}
    for ranked_ids in ranked_lists:
        for rank, chunk_id in enumerate(ranked_ids, start=1):
            scores[chunk_id] = scores.get(chunk_id, 0.0) + 1.0 / (k + rank)
    return sorted(scores.items(), key=lambda item: item[1], reverse=True)[:top_n]


def build_tool_envelope(
    hits: list[dict[str, str]],
    searched_sources: list[str],
    backend_error: str | None = None,
) -> dict[str, object]:
    """Distinguish transient outages (isError=True) from legitimate empty results."""
    if backend_error is not None:
        return {
            "isError": True,
            "error": backend_error,
            "coverage_note": (
                f"Search failed for {searched_sources}. Do not conclude absence; "
                "report a temporary retrieval outage and ask the user to retry."
            ),
            "results": [],
        }
    return {
        "isError": False,
        "coverage_note": (
            f"Searched {len(searched_sources)} sources ({', '.join(searched_sources)}); "
            f"returned {len(hits)} authorized matches."
        ),
        "results": hits,
    }
```

Notice how clean the boundary is: `acl_prefilter` prevents unauthorized data from ever reaching scoring or the prompt, `reciprocal_rank_fusion` keeps lexical and semantic lists balanced, and `build_tool_envelope` prevents the model from mistaking a crashed search service for proof that a policy does not exist. (Source references: `SRC-041`.)

*Transition:* Finding the right chunks is only half of the engineering contract. Next, you must ensure the generator presents those chunks honestly—citing exact spans, surfacing conflicts instead of blending them, and saying `"not found"` when the evidence is missing.

---

## 4. Grounding Practices That Stop Confident Hallucinations

Strong retrieval still produces bad answers if the generation layer is sloppy. Production grounding relies on four non-negotiable habits.

### 4.1 Source Citations and the Two-Step Cite-Then-Extract Pipeline

On Anthropic's Claude API, the **Citations API** automatically attaches exact source references to generated claims—1-indexed page ranges for PDFs and 0-indexed character spans for plain text. However, **structured outputs (`output_config.format`) are incompatible with the Citations API** in the same API call (`HTTP 400` / unsupported combination).

When a downstream workflow requires *both* verified citations *and* strict JavaScript Object Notation (JSON) schema compliance, use a **two-step cite-then-extract pipeline**:

1. **Step 1 (Cite):** Call Claude with your source documents and the Citations API enabled. Produce a grounded prose answer containing exact inline citation blocks tied to page numbers or character offsets.
2. **Step 2 (Extract):** Call Claude with `output_config={"format": {"type": "json_schema", "schema": ...}}` (passing the Step 1 grounded answer and its citation metadata—no raw Citations API flag enabled) to transform the verified claims and their citation references into a strict, schema-validated JSON payload.

This separation preserves machine-readable JSON downstream without sacrificing auditability or triggering an incompatible API parameter combination. (Source references: `SRC-007`, `SRC-015`.)

### 4.2 Conflicting Sources: Surface Both, Never Average

Enterprise corpora routinely contain contradictions—for example, a 2024 onboarding wiki stating a 15-day refund window and a signed 2026 Master Services Agreement (MSA) stating a 30-day refund window. If you instruct a model vaguely to "synthesize the best answer," it may silently average them into "about 22 days" or pick whichever chunk appeared higher in the prompt.

Instead, enforce a conflict-handling policy inside your system prompt and output schema:

- **Detect and present both positions explicitly**, attaching the document title, effective date, authority level, and citation to each claim.
- **Never average, reconcile silently, or drop the older source** unless an explicit precedence rule (for example, "signed legal contract supersedes marketing wiki") is both documented and shown to the user.
- **Flag ambiguity for human review** when two authoritative documents share the same effective date and disagree on numbers or obligations.

### 4.3 Empty Result vs. API Timeout (`isError: false` vs. `isError: true` + Coverage Note)

To a poorly prompted model, `[]` (no matching documents) and `504 Gateway Timeout` look remarkably similar if both get flattened into an empty text string. That creates a dangerous silent failure: the model confidently tells a support agent *"There is no compliance hold on this account"* when the compliance database was actually down.

Treat these two states differently at the tool-return boundary:

| Retrieval Outcome | Tool Flag | Meaning | Required Model Behavior |
|---|---|---|---|
| **Legitimate Empty Result** | `isError: false` with `results: []` and a Coverage Note | The authorized index was healthy and searched, and zero matching documents were found. | State clearly that nothing was found across the named sources searched; note ACL scope limits if applicable. |
| **API Timeout / Backend Failure** | `isError: true` with error reason and a Coverage Note | One or more indices could not be reached or timed out before completing. | Refuse to claim absence; disclose which source failed, present any partial results labeled with their coverage gap, and recommend retry or escalation. |

### 4.4 Abstaining With `"not found"` Instead of Hallucinating

Models trained to be helpful resist refusing a question. Without explicit abstention rules and evaluation tests that *reward* saying `"not found"` on unanswerable queries, models will stitch together loosely related facts.

Make abstention concrete:

- **Require exact evidence support:** Every factual claim must map to a retrieved passage ID; if no passage directly answers the question, return `"not found"` with a brief Coverage Note stating what was searched.
- **Include unanswerable queries in your evaluation set:** Measure both **false abstention** (refusing when the answer *was* present) and **hallucination on missing evidence** (answering when it should have abstained).

*Transition:* When an answer turns out wrong, vague, or ungrounded in production, randomly tweaking the system prompt usually wastes days. You need a disciplined method to localize which stage of the pipeline actually failed.

---

## 5. Diagnosing Retrieval Failures by Stage (`D4.1` and `D5.1`)

When a grounded system produces a bad answer, **always inspect the pipeline from left to right**: Ingestion/Chunking → Embedding/Index → ACL Filter → Hybrid Search → Reranker → Generator. Each stage leaves a distinct diagnostic signature.

| Failing Stage | Observable Symptom | How to Confirm Quickly | Targeted Fix |
|---|---|---|---|
| **1. Chunking Loss** | The document exists and mentions the fact, yet no chunk contains both the entity name and the numerical rule together. | Search the raw chunk store for the exact phrase; observe a split sentence, orphaned table row, or missing section header. | Switch to structure-aware chunking, add heading breadcrumbs, or adopt parent-child indexing. |
| **2. Embedding Mismatch / Drift** | Semantic queries return unrelated boilerplate even though keywords are clear; `Recall@50` plunged right after a model or library upgrade. | Compare `embedding_model_version` on stored vectors against the query encoder version; check `BM25` recall versus dense recall separately. | Re-index cleanly into a shadow index with one consistent embedding model and swap aliases atomically. |
| **3. ACL Over-Filtering** | Zero results (`isError: false`) appear for a user who insists they can view the document directly in the source application. | Run the exact same query with the user's real group claims versus an admin test probe in staging; compare `allowed_groups` metadata drift. | Fix identity/group sync lag between the source app and the search index, or check stale tenant tags. |
| **4. Reranker Truncation** | The winning chunk **is** present in the top 50 hybrid search candidates (`Recall@50` is high), yet it disappears before reaching the top 5 sent to the prompt (`Recall@5` is low). | Log the candidate rank *before* and *after* the cross-encoder reranker on the failing trace. | Increase reranker `top_n`, inspect whether the cross-encoder penalizes long structured tables, or upgrade/fine-tune the reranker. |
| **5. Generator Ignoring Context** | The exact right chunk sits clearly inside the top 5 prompt context, yet the answer omits it, contradicts it, or hallucinates a stale value. | Inspect the exact prompt payload sent to Claude and check context faithfulness metrics (`Faithfulness` drops while `ContextRecall` stays high). | Tighten grounding/citation instructions, reduce distracting low-relevance chunks ("lost in the middle"), or move the prompt to stronger reasoning effort. |

### Automated Stage Evaluation With Ragas (`>=0.4.0`)

Manually inspecting traces catches bugs reactively. To catch regressions before deployment, automate stage-specific metrics using **`ragas>=0.4.0`**, which replaces legacy class imports with collection-based metrics under `ragas.metrics.collections`, configures the judge via `llm_factory`, and runs asynchronously with `await scorer.ascore(...)`.

- **`ContextRecall`** checks whether retrieval surfaced the evidence required to answer the reference question (stages 1–4).
- **`Faithfulness`** checks whether every claim in the generated answer is supported strictly by the retrieved context rather than model memory (stage 5).

```python
from openai import AsyncOpenAI
from ragas.llms import llm_factory
from ragas.metrics.collections import Faithfulness


async def check_faithfulness(
    user_input: str,
    response: str,
    retrieved_contexts: list[str],
) -> float:
    """Evaluate grounding using ragas>=0.4.0 collection metrics and ascore()."""
    client = AsyncOpenAI()
    evaluator_llm = llm_factory("gpt-4o-mini", client=client)
    scorer = Faithfulness(llm=evaluator_llm)
    result = await scorer.ascore(
        user_input=user_input,
        response=response,
        retrieved_contexts=retrieved_contexts,
    )
    return float(result.value)
```

*(Note: This snippet requires the optional `ragas>=0.4.0` and `openai` packages and illustrates the modern collection metric API rather than legacy `ragas.metrics` imports. Source references: `SRC-045`.)*

---

## 6. Common Exam Traps (`CCDV-P`)

The table below summarizes the high-frequency distractors exam writers plant around retrieval and grounding questions.

| Exam Trap (Plausible-Sounding Wrong Choice) | Why It Fails in Production | Correct `CCDV-P` Answer |
|---|---|---|
| **Filtering ACLs *after* LLM generation** | Confidential snippets enter the model context, leak through paraphrasing or prompt injection, and skew top-K ranking away from documents the user can actually see. | Always enforce **ACL pre-filtering inside the retrieval index** before scoring or returning chunks to the model. |
| **Adding raw `BM25` and cosine similarity scores directly** | `BM25` scores are unbounded floats while cosine scores range from `-1` to `1`, so one retriever silently overwhelms the other. | Use **Reciprocal Rank Fusion (RRF)** (`1 / (k + rank)`) or validated score normalization before reranking. |
| **Enabling Citations API and `output_config.format` in the same request** | Anthropic's API rejects combining the Citations API with structured outputs (`output_config.format`) in a single call. | Use a **two-step cite-then-extract pipeline**: generate cited prose first, then extract structured JSON in step two. |
| **Averaging or silently picking between conflicting sources** | Produces fabricated middle-ground numbers or hides legal/policy discrepancies from the user. | **Surface both sources with dates and citations**, noting authority precedence only if explicitly defined. |
| **Treating an HTTP 504 timeout the same as zero search hits** | Causes the assistant to falsely assert that a policy, claim, or restriction does not exist when the index was actually unreachable. | Return `isError: true` with a **Coverage Note** on outages; reserve `isError: false` with empty results for healthy searches that found nothing. |
| **Re-indexing only new documents after changing the embedding model** | Mixes incompatible vector spaces (**embedding drift**), quietly destroying semantic recall. | Build a **shadow index** with one consistent model version, verify offline recall, and swap an alias atomically. |
| **Blaming the prompt when `Recall@50` is high and `Recall@5` is low** | The prompt never received the winning document because the reranker dropped it upstream. | Tune or inspect the **cross-encoder reranker** stage; do not waste time rewriting prompt instructions until the chunk enters the context. |

---

## 7. Self-Test Check (4 Exam-Style Questions)

Work through each scenario before expanding the answer key. Every question uses the full four-part explanation format required across `CERTIFICATION-PREP/`.

<details>
<summary><strong>Q1. Combining Citations With Strict JSON Output</strong></summary>

A compliance team wants Claude to answer customer questions over a set of PDF policy manuals. Downstream billing software requires a strict JSON payload validated by JSON Schema, and auditors demand verifiable page-level citations from the PDFs. Which design should you implement?

- **A.** Enable both the Citations API and `output_config.format` with `strict: true` inside a single `messages.create()` call.
- **B.** Drop the Citations API and ask Claude inside the system prompt to guess page numbers as JSON fields.
- **C.** Run a two-step cite-then-extract pipeline: call Claude with the Citations API enabled to produce cited prose, then pass that grounded answer into a second call using `output_config.format` to emit strict JSON.
- **D.** Switch from PDFs to cached full-context prompts and disable schema validation so the model can output Markdown tables.

> **Answer Key & Rationale**
>
> - **Domain & Main Topic:** `D2.4` — Grounded Citations and Structured Output Integration
> - **Correct Answer:** **C**
> - **Why Correct:** The Citations API is incompatible with `output_config.format` in a single request. Splitting the workflow into Step 1 (cited prose with verified 1-indexed PDF page references) and Step 2 (strict JSON extraction using `output_config.format` over the grounded text and citation metadata) satisfies both auditors and downstream schema validation cleanly.
> - **Why Other Options Are Incorrect:**
>   - **A.** Incorrect because Anthropic rejects combining `output_config.format` and the Citations API in the same API call.
>   - **B.** Incorrect because prompt-guessed page numbers are unverified, prone to hallucination, and fail auditability standards compared to API-verified citation spans.
>   - **D.** Incorrect because disabling schema validation breaks the downstream billing contract and does not solve verified page-level citations.
> - **When to Pick Which (Exam Hint):** Whenever a prompt asks for **both** Anthropic Citations API guarantees **and** strict `output_config.format` JSON schema output, immediately look for the **two-step cite-then-extract pipeline**.

</details>

<details>
<summary><strong>Q2. Handling a Transient Search Timeout vs. Empty Results</strong></summary>

An internal HR assistant queries two Model Context Protocol (MCP) tools: `policy_kb_search` and `employee_exceptions_search`. During a brief network brownout, `employee_exceptions_search` times out while `policy_kb_search` succeeds and returns zero matching rows. How should the tool wrapper and assistant handle this?

- **A.** Return `[]` for both tools and tell the employee that no exception exists and no policy covers their request.
- **B.** Return `isError: false` with a Coverage Note for `policy_kb_search`, and `isError: true` with a Coverage Note for `employee_exceptions_search`; instruct the model to report the healthy empty search separately from the temporary outage without asserting absence on the failed source.
- **C.** Retry `employee_exceptions_search` infinitely until it succeeds so the model never sees an error.
- **D.** Instruct the model to answer the employee's question using its pretrained general knowledge so the user still gets a fast answer.

> **Answer Key & Rationale**
>
> - **Domain & Main Topic:** `D2.4` — Retrieval Error Semantics and Coverage Notes
> - **Correct Answer:** **B**
> - **Why Correct:** Separating `isError: false` (healthy index, genuinely zero hits) from `isError: true` (timeout or service failure) alongside an explicit Coverage Note prevents silent false negatives. The user gets truthful visibility into what was searched versus what could not be reached.
> - **Why Other Options Are Incorrect:**
>   - **A.** Incorrect because flattening a timeout into `[]` tricks the model into claiming no exception exists when the system never checked the exceptions store.
>   - **C.** Incorrect because unbounded retries exhaust latency budgets and can trigger cascading outages.
>   - **D.** Incorrect because answering internal HR exception questions from pretrained memory violates grounding and creates hallucinated policy commitments.
> - **When to Pick Which (Exam Hint):** Look for the explicit distinction between **healthy empty (`isError: false`)** and **failed lookup (`isError: true`)** paired with a **Coverage Note** disclosing partial coverage.

</details>

<details>
<summary><strong>Q3. Localizing a Retrieval Regression After a Pipeline Update</strong></summary>

After upgrading both the embedding model and the cross-encoder reranker on a 400,000-document legal archive, production answers start missing key indemnity clauses. Your offline evaluation suite shows `Recall@50` before reranking is 94%, `Recall@5` after reranking dropped from 86% to 31%, and `Faithfulness` on the chunks that *are* retrieved remains 95%. Where should you investigate first?

- **A.** Rewrite the generator system prompt to tell Claude to read more carefully.
- **B.** Roll back the chunking strategy from heading-aware splitting to 100-token fixed windows.
- **C.** Inspect and roll back or tune the **cross-encoder reranker** stage, because the clauses are surviving hybrid search into the top 50 but getting truncated before reaching the top 5.
- **D.** Increase `BM25` keyword boosting while leaving the reranker unchanged.

> **Answer Key & Rationale**
>
> - **Domain & Main Topic:** `D4.1` / `D5.1` — Stage-by-Stage Retrieval Failure Diagnosis
> - **Correct Answer:** **C**
> - **Why Correct:** A `Recall@50` of 94% proves chunking, ACL filtering, and hybrid search are finding the indemnity clauses. The sharp collapse between `Recall@50` (94%) and `Recall@5` (31%) isolates the fault squarely inside the **cross-encoder reranker**, while 95% `Faithfulness` confirms the generator is faithfully using whatever it receives.
> - **Why Other Options Are Incorrect:**
>   - **A.** Incorrect because the generator never sees the missing clauses and already scores 95% faithfulness on retrieved context.
>   - **B.** Incorrect because 94% `Recall@50` shows the chunks are already intact and retrievable; shrinking chunks to 100 tokens would likely sever indemnity clauses even further.
>   - **D.** Incorrect because upstream retrieval already surfaces the clauses inside the top 50 candidates; changing `BM25` weights does not address why the reranker demotes them.
> - **When to Pick Which (Exam Hint):** Compare **pre-rerank recall (`Recall@50`)** against **post-rerank recall (`Recall@5`)** and **`Faithfulness`**. A big gap between `Recall@50` and `Recall@5` always points to **reranker truncation**.

</details>

<details>
<summary><strong>Q4. Reconciling Conflicting Policy Documents</strong></summary>

A customer asks how many days they have to return an enterprise hardware appliance. Hybrid retrieval returns two authorized documents: a 2024 Help Center article stating **14 days** and a 2026 signed addendum stating **30 days**. There is no explicit override flag in the index metadata. What is the safest grounded response?

- **A.** Average the two numbers and tell the customer they have 22 days to return the appliance.
- **B.** Silently pick the 14-day article because it had a slightly higher `BM25` score from exact keyword matches.
- **C.** Present **both** conflicting statements explicitly with their document titles, effective dates (2024 vs. 2026), and citations, and note that the contradiction should be confirmed with the account team or legal policy owner.
- **D.** Return `"not found"` and omit both documents completely to avoid confusing the customer.

> **Answer Key & Rationale**
>
> - **Domain & Main Topic:** `D2.4` — Grounding With Conflicting Sources
> - **Correct Answer:** **C**
> - **Why Correct:** When authoritative retrieved sources disagree without a verified machine-readable precedence rule, transparent grounding requires showing both claims with exact dates, titles, and citations so the user (or reviewer) can make an informed decision without fabricated reconciliation.
> - **Why Other Options Are Incorrect:**
>   - **A.** Incorrect because averaging two legal terms creates a completely fabricated policy number (`22 days`) that appears in neither source.
>   - **B.** Incorrect because a higher lexical match score does not determine legal precedence over a newer signed addendum.
>   - **D.** Incorrect because relevant, authorized documents *were* found; claiming `"not found"` hides valid evidence and misleads the user.
> - **When to Pick Which (Exam Hint):** Whenever retrieved sources contradict each other, reject any option that **averages**, **silently chooses by retrieval score**, or **hides the conflict**. Pick the option that **cites both with dates**.

</details>

---

## 8. Key Cross-References & Source Ledger Anchors

- **Internal Study Guides:**
  - [D2: Production Integration and Reliability](../Domain-Study-Guides/D2-Production-Integration-Reliability.md) — Tool error envelopes, retry semantics, and `D2.4` blueprint checklist.
  - [D4: Advanced Debugging and Incident Response](../Domain-Study-Guides/D4-Advanced-Debugging-Incident-Response.md) — Trace-based fault localization (`D4.1`) for multi-stage pipelines.
  - [D5: Evaluation Engineering and QA](../Domain-Study-Guides/D5-Evaluation-Engineering-QA.md) — Automated offline evals, golden datasets, and regression gates (`D5.1`).
  - [CCDV-P Scenario Bank](./Scenarios.md) — Multi-constraint production cases and follow-up twisters.
- **Verified External Source Ledger References (`RESEARCH/SOURCE-LEDGER.md`):**
  - `SRC-007` — Structured outputs (`output_config.format` GA, Citations API incompatibility).
  - `SRC-015` — Citations API (1-indexed PDF pages, 0-indexed text character spans).
  - `SRC-041` — Best Matching 25 (`BM25`) and Reciprocal Rank Fusion (`1 / (k + rank)`).
  - `SRC-045` — Information Retrieval metrics and `ragas>=0.4.0` (`ragas.metrics.collections`, `llm_factory`, `await scorer.ascore(...)`).
