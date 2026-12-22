# 🎬 Deep-Dive Scenario: Structured Data Extraction (`CCDV-F v1.1`)

> 🔗 **Cross-Domain Synthesis:** Unifies `S01` (`D1.1`), `S06` (`D2.1`), `S14` (`D5.1`), and `S18` (`D6.2`–`D6.3`) in [`Scenarios.md`](./Scenarios.md) into one end-to-end extraction playbook.

---

## 1. The Big Picture (In Plain English)

Imagine an accounts-payable or medical-intake pipeline that reads messy PDFs, receipts, and forms into PostgreSQL/JSON, checks arithmetic, and escalates uncertain cases. Three goals define the contract:
- **📐 Guaranteed JSON shape:** Valid schema output on every run.
- **🚫 Zero fabricated facts:** Missing fields stay `null` instead of being guessed.
- **✅ Modern SDK safety:** No `400` errors on Claude `4.6+` / `5.x`.

**Everyday Analogy — A Customs Declaration with an "N/A" Box:**
If a customs form has a mandatory box asking for *"Serial Number of Secondary Electronics"* and offers no `"N/A"` or `"None"` option, travelers who do not carry a second device are pressured to write something anyway. In structured JSON extraction, marking an optional field (such as `tax_id` or `purchase_order_number`) as a required non-null `"string"` forces Claude to invent a realistic fake value whenever the document omits it.

- **Domains Tested (`CCDV-F v1.1`):**
  - **Domain 1 (`17%`):** `D1.1` (Deterministic workflow vs. autonomous ReAct loop)
  - **Domain 2 (`20%`):** `D2.1` (`output_config.format`, Realtime vs. Message Batches API, `ZDR` exclusion)
  - **Domain 4 (`10%`):** `D4.2` (Failure-mode isolation & bounded closed-loop retry vs. fast-fail)
  - **Domain 5 (`12%`):** `D5.1` (`thinking={"type": "adaptive"}`, no `temperature` or prefill on `4.7+`/`5.x`), `D5.2` (Haiku `5.5` `>100K` `5x` price cliff)
  - **Domain 6 (`15%`):** `D6.3` (Strict schema validation, defensive fallback parsing, `output_config.format` + `citations` incompatibility)

### Top 3 `CCDV-F v1.1` Mistakes to Watch Out For
1. **Assuming valid JSON means true facts:** `output_config={"format": ...}` enforces **syntax and types**, not arithmetic or truth. You still need deterministic Python checks (`abs(subtotal + tax - total) < 0.02`) before writing to a database.
2. **Using `4.5`-era habits on `4.6+` / `5.x`:** Passing assistant prefill `"{"` (`4.6+`), `budget_tokens` (`4.7+`/`5.x`), `temperature=0.0` (`4.7+`/`5.x`), or combining `output_config.format` with `citations={"enabled": True}` in one call all return **`400 BadRequestError`**.
3. **Retrying when a fact is absent from the source document:** If a receipt has no `tax_id`, retrying cannot conjure ink onto the page—it only pressures the model to hallucinate.

---

## 2. Core Terminology & Study-Guide Anchor

For complete schema syntax, batch limits, and model-tier tables, see [D1 Study Guide](../Domain-Study-Guides/D1-Agents-and-Workflows.md), [D2 Study Guide](../Domain-Study-Guides/D2-Applications-and-Integration.md), [D5 Study Guide](../Domain-Study-Guides/D5-Model-Selection-and-Optimization.md), and [D6 Study Guide](../Domain-Study-Guides/D6-Prompt-and-Context-Engineering.md). Key terms in this scenario:
- **`output_config.format`:** Constrains token generation to a JSON Schema (or Pydantic model via `.parse()`), guaranteeing valid syntax without guaranteeing factual accuracy.
- **Zero Data Retention (`ZDR`):** A contractual retention policy; Message Batches results are stored for `29` days and are **excluded** from `ZDR`.
- **Haiku `5.5` `>100K` price cliff:** Requests exceeding `100,000` input tokens on `claude-haiku-5-5` trigger a `5x` price jump, making `claude-sonnet-5-5` the safer choice for large dossiers.

---

## 3. How the System Works (End-to-End Extraction Flow)

```mermaid
---
config:
  htmlLabels: false
  fontFamily: "Arial, sans-serif"
  flowchart:
    padding: 16
---
flowchart TD
    Doc["Messy Document\n(PDF / Scan / Receipt)"] --> Lane{"SLA >= 1h AND\nNo ZDR Required?"}
    Lane -->|"Yes"| Batch["Message Batches API\n(50% Off, custom_id,\n100k / 256MB max)"]
    Lane -->|"No (Live / ZDR)"| RT["Realtime Messages API\n(Haiku 5.5 <= 100K,\nSonnet 5.5 > 100K)"]
    Batch --> Mode{"Need Span-Level\nCitations API?"}
    RT --> Mode
    Mode -->|"Yes (2-Step)"| Step1["Step 1: Cite First\n(citations enabled)\n-> Step 2: output_config"]
    Mode -->|"No (1-Step)"| Step2["output_config.format\n(Nullable fields +\nother/unclear enum)"]
    Step1 --> Parse["Defensive JSON Parse\n+ Schema Validation"]
    Step2 --> Parse
    Parse --> Math{"Layer 2: Python Math\nsubtotal + tax == total?"}
    Math -->|"Fixable Error\n(retries < 2)"| Retry["3-Part Closed-Loop\nRetry (Doc + Bad JSON\n+ Exact Math Delta)"]
    Retry --> Parse
    Math -->|"Unfixable / Absent"| Human["Human Triage Queue"]
    Math -->|"Pass"| Conf{"Confidence Router"}
    Conf -->|"High (>= 0.90)"| Auto["Auto-Save to ERP\n+ 10% Stratified Audit"]
    Conf -->|"Medium (0.70-0.89)"| Spot["Spot-Check Queue"]
    Conf -->|"Low (< 0.70)"| Human
```

### Four-Stage Extraction Flow
1. **Pick the API lane & model tier (`D2.1`, `D5.2`):** Keep control flow in a deterministic Python **workflow** (`extract -> check math -> insert`), not an autonomous ReAct loop. Route live `< 2s` or `ZDR` workloads to **Realtime**; route non-`ZDR` `<= 24h` backlogs to **Message Batches** (`50%` off, `<= 100,000` requests and `<= 256 MB` per batch). Use `claude-haiku-5-5` for `<= 100K` tokens and `claude-sonnet-5-5` above `100K` to avoid Haiku's `5x` price cliff.
2. **Build a `400`-safe schema & citations pipeline (`D5.1`, `D6.3`):** Declare absent-prone fields as `["string", "null"]` and add `"other"` / `"unclear"` escape hatches to enums. Never pass assistant prefill, `budget_tokens`, `temperature`/`top_p`/`top_k`, or `citations={"enabled": True}` alongside `output_config.format`—if you need both Citations and JSON, split into a **2-step pipeline** (cite first, extract JSON second):
   ```python
   response = client.messages.create(
       model="claude-haiku-5-5",
       max_tokens=1024,
       output_config={"effort": "low", "format": {"type": "json_schema", "schema": EXTRACTION_SCHEMA}},
       messages=[{"role": "user", "content": doc_text}],
   )
   ```
3. **Validate deterministically & isolate retries (`D4.2`, `D6.3`):** Verify `stop_reason == "end_turn"`, strip any fallback markdown fences, and check `abs(subtotal + tax_amount - total_amount) < 0.02`. On fixable math mismatches, send a **3-part closed-loop retry** (document + bad JSON + exact math delta); on absent source fields (`tax_id: null`), accept `null` immediately.
4. **Route & audit (`D4.1`):** Auto-commit `>= 0.90` confidence records while sampling **10% stratified** across vendors and document types to catch silent template drift.

### Worked Trace: Backlog Scale, `ZDR` & Price-Cliff Routing

| Scenario Variant | Binding Constraint | Selected Lane & Model | Outcome |
|---|---|---|---|
| **50K archived PDFs (`45K` tok, no `ZDR`)** | `12h` SLA, no `ZDR` | `message_batches` + `haiku-5-5` + `cache_control` | `50%` Batch discount stacked with cache reads |
| **120K archived PDFs (`45K` tok, no `ZDR`)** | Exceeds `100K`/batch | 2 batches (`60K` each) on `haiku-5-5` | Respects `100K` requests / `256 MB` ceiling |
| **50K medical intakes (`ZDR` required)** | Strict `0`-day `ZDR` | `realtime_messages` + `haiku-5-5` | Batch API disqualified (29-day retention) |
| **130K-token multi-page dossier** | `>100K` tokens | `claude-sonnet-5-5` | Avoids `haiku-5-5`'s `5x` price cliff above `100K` |

---

## 4. Cross-Domain Practice Questions

> 💡 For `S01` (workflow vs. agent), `S06` (batch vs. `ZDR`), `S14` (`4.6+`/`5.x` `400` traps), and `S18` (citations + `output_config`), practice in [`Scenarios.md`](./Scenarios.md). Below are two targeted synthesis questions.

### Q1. Stopping Fabricated Tax IDs Without Dropping Schema Enforcement
An accounts payable pipeline uses `output_config={"format": ...}` to extract vendor receipts. Cash receipts frequently omit a vendor Tax ID, yet the model keeps inventing strings like `"TAX-001928"`. In the schema, `tax_id` is declared as `{"type": "string"}` in `required`. What fixes the root cause?

- **A)** Keep `"type": "string"` and add *"NEVER invent a Tax ID"* in uppercase to the `system` prompt.
- **B)** Change `tax_id` to `{"type": ["string", "null"]}` (or nullable) and instruct the model to return `null` when absent.
- **C)** Add a `max_turns=5` autonomous `ClaudeSDKClient` loop so the model retries whenever `tax_id` looks fake.
- **D)** Set `temperature=0.0` on `claude-haiku-5-5` so the model stops guessing.

<details>
<summary>Show Answer & Explanation</summary>

- **Domain & Main Topic:** `D6.3` (Structured Output and Defensive Parsing)
- **Why Correct (`B`):** Strict JSON schema constraints are enforced at token generation time. If `tax_id` only allows `"string"`, the grammar forbids `null`, forcing the model to fabricate characters. Allowing `null` removes the structural pressure cleanly.
- **Why Other Options Are Incorrect:**
  - **A is wrong:** Probabilistic prompt instructions cannot override a hard JSON grammar constraint that forbids `null`.
  - **C is wrong:** Retrying absent source data cannot conjure text onto the receipt and turns a deterministic workflow into an expensive loop.
  - **D is wrong:** `temperature=0.0` returns `400` on `4.7+`/`5.x` and does not override schema constraints on any model.
- **When to Pick Which (Exam Hint):** If a schema-constrained extractor hallucinates values for missing fields, fix the **schema** (`["string", "null"]`, `"other"`/`"unclear"` enums) before touching prompts or retries.

</details>

---

### Q2. Nightly 120,000-Document Backlog Under Batch Limits & `ZDR`
A compliance team must extract structured JSON from 120,000 archived contracts (`~45,000` tokens each) overnight within a 12-hour window. Legal confirms **Zero Data Retention (`ZDR`) is NOT required** for this archive. What is the most cost-effective compliant architecture?

- **A)** Submit two batches of 60,000 requests each to the **Message Batches API** using `claude-haiku-5-5` with `cache_control` on the shared extraction instructions.
- **B)** Submit all 120,000 requests in a single Message Batches API call to minimize HTTP overhead.
- **C)** Run 200 concurrent workers against the Realtime Messages API because Batch API results are excluded from `ZDR`.
- **D)** Route all 120,000 contracts to `claude-opus-5-5` via Realtime API with `effort="max"`.

<details>
<summary>Show Answer & Explanation</summary>

- **Domain & Main Topic:** `D2.1` (Realtime vs. Batch Processing) & `D5.2` / `D5.3` (Model Tier & Cost Optimization)
- **Why Correct (`A`):** Because `ZDR` is not required and the SLA is 12 hours (`< 24h` Batch window), the Message Batches API gives a **50% discount** that stacks with prompt caching (`cache_control`). Splitting 120,000 items into two `60,000`-item batches respects the **`100,000` requests / `256 MB` per-batch ceiling**, and `45,000` tokens stays safely under `claude-haiku-5-5`'s `100K` `5x` price cliff.
- **Why Other Options Are Incorrect:**
  - **B is wrong:** Exceeds the `100,000`-request per-batch ceiling.
  - **C is wrong:** The prompt explicitly states `ZDR` is *not* required, so paying `2x` Realtime pricing wastes `50%` of token spend.
  - **D is wrong:** `claude-opus-5-5` with `effort="max"` on Realtime API is massively over-provisioned for structured extraction.
- **When to Pick Which (Exam Hint):** Check three gates before picking Message Batches: (1) SLA tolerates up to `24h`, (2) `ZDR` is **not** required, and (3) each batch stays `<= 100,000` requests and `<= 256 MB`.

</details>

---

## 5. Self-Check & Exam-Day Memory Hook

**Exam-Day Memory Hook:** *"Use a Python workflow for fixed steps, `output_config.format` with nullable fields for missing data, deterministic Python for arithmetic (`< 0.02`), a two-step pipeline for Citations + JSON (never `temperature`/prefill/`budget_tokens` on `5.x`), and Message Batches (`<= 100K` / `256 MB`) for non-`ZDR` backlogs—while keeping `>100K`-token docs off Haiku `5.5`."*
