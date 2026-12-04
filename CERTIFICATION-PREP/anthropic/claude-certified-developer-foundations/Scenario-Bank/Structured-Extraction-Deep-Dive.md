# 🎬 Deep-Dive Scenario: Structured Data Extraction (`CCDV-F v1.1`)

> 🔗 **Cross-Domain Synthesis:** In [`Scenarios.md`](./Scenarios.md), structured extraction invariants are split across `S01` (`D1.1`), `S06` (`D2.1`), `S14` (`D5.1`), and `S18` (`D6.2`–`D6.3`). This deep-dive weaves them into one end-to-end learning guide with minimal illustrative snippets.

---

## 1. The Big Picture (In Plain English)

Imagine an accounts payable or medical intake pipeline that reads messy PDFs, receipts, and forms, turns them into clean JSON for a database, checks that the numbers actually add up, and routes uncertain cases to human reviewers. The core challenge is simple to state and tricky in production: **guarantee valid JSON shape every time without letting the model invent facts that are not on the page, and without triggering `400` API errors on Claude `4.6+` / `5.x`.**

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

## 2. How the System Works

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

### Walkthrough of the Flow
1. **Pick the right API lane & model tier (`D2.1`, `D5.2`):** Live or Zero Data Retention (`ZDR`) workloads must use the **Realtime Messages API** because Message Batches results are retained for 29 days and excluded from `ZDR`. Non-ZDR backlogs go to **Message Batches** (`50%` discount, `24h` window, `100,000` requests / `256 MB` per batch). Route `<= 100K`-token documents to `claude-haiku-5-5`, and keep `> 100K`-token documents on `claude-sonnet-5-5` to avoid Haiku `5.5`'s `5x` price cliff.
2. **Avoid `400` API traps (`D5.1`, `D6.3`):** Use `output_config={"format": ...}` (or `.parse(output_format=PydanticModel)`) without assistant prefill or `temperature=0.0`. If you need span-level `citations={"enabled": True}`, split into a **2-step pipeline** (cite first, extract JSON second) because `output_config.format` and `citations` are incompatible in one call.
3. **Validate deterministically in Python (`D1.1`, `D4.2`, `D6.3`):** Keep control flow in Python (a **workflow**, not an autonomous ReAct agent). Check `abs(subtotal + tax_amount - total_amount) < 0.02` (penny-rounding tolerance).
4. **Retry only fixable errors (`D4.2`):** When math fails, send a 3-part retry (original document + failed JSON + exact mismatch). When an optional field is absent from the source, accept `null` and never retry.
5. **Audit high-confidence outputs (`D4.1`):** Auto-commit high-confidence records while sampling **10% stratified** across vendors and document types to catch silent template drift.

---

## 3. Core Design Rules (Why Naive Fixes Fail)

1. **Enforce JSON shape at the schema layer—not by begging in the prompt:**
   Asking *"Return ONLY raw JSON, no backticks"* is probabilistic and still leaks markdown fences or intro prose. Use `output_config={"format": {"type": "json_schema", "schema": ...}}` (or `.parse(output_format=PydanticModel)`) and wrap any free-text fallback in fence-stripping + Pydantic validation.
2. **Mark missing-prone fields as nullable and give enums an escape hatch:**
   If `tax_id` is declared as `{"type": "string"}` inside `required`, constrained decoding forbids `null` and forces Claude to invent a plausible string. Declare absent-prone fields as `["string", "null"]`, and add `"other"` + `"unclear"` (with a nullable `other_category_detail`) to enums.
3. **Never carry `4.5`-era habits onto `4.6+` / `5.x`:**
   Assistant prefill `"{"` (`4.6+`), manual `budget_tokens` (`4.7+`/`5.x`), `temperature=0.0` (`4.7+`/`5.x`), and combining `output_config.format` with `citations={"enabled": True}` in one request all return **`400 BadRequestError`**. Use `thinking={"type": "adaptive"}` + `output_config.effort`, and split Citations + JSON into a **2-step pipeline** (cite first, extract JSON second):
   ```python
   # Compliant v1.1 extraction request (no prefill, no temperature, no citations)
   response = client.messages.create(
       model="claude-haiku-5-5",
       max_tokens=1024,
       output_config={"effort": "low", "format": {"type": "json_schema", "schema": EXTRACTION_SCHEMA}},
       messages=[{"role": "user", "content": doc_text}],
   )
   ```
4. **Use 3-part closed-loop retries for fixable math—fast-fail on absent facts:**
   When `abs(subtotal + tax_amount - total_amount) >= 0.02`, send back (1) the original document, (2) the failed JSON, and (3) the exact math delta. When `tax_id` is `None` and the receipt contains no tax marker, accept `null` immediately—retrying absent data only causes hallucination:
   ```python
   # Deterministic math check with penny-rounding tolerance (0.02)
   delta = (record["subtotal"] + record["tax_amount"]) - record["total_amount"]
   if abs(delta) >= 0.02:
       retry_prompt = f"Doc:\n{doc_text}\nBad JSON:\n{raw_json}\nFix delta: {delta:.2f}"
   ```
   ```json
   // Sample .parse() / output_config.format response: verify stop_reason == "end_turn" before reading parsed_output
   {
     "stop_reason": "end_turn",
     "content": [
       {"type": "thinking", "thinking": "..."},
       {"type": "text", "text": "{\"vendor\":\"Acme\",\"tax_id\":null}"}
     ],
     "parsed_output": {
       "vendor": "Acme",
       "tax_id": null
     }
   }
   ```

### Worked Trace: 50,000-Invoice Overnight Backlog vs. Live `ZDR` Intake

| Scenario Variant | Binding Constraint | Selected Lane & Model | Cost / Behavior Outcome |
|---|---|---|---|
| **50K archived PDFs (`45K` tok/doc, no `ZDR`)** | `12h` SLA, no `ZDR` | `message_batches` + `claude-haiku-5-5` + `cache_control` | `50%` Batch discount stacked with cache reads; fits `<= 100K` batch limit |
| **120K archived PDFs (`45K` tok/doc, no `ZDR`)** | Exceeds `100K`/batch | 2 batches (`60K` each) on `claude-haiku-5-5` | Stays under `100K` requests / `256 MB` per-batch ceiling |
| **50K medical intakes (`ZDR` required)** | Strict `0`-day `ZDR` | `realtime_messages` + `claude-haiku-5-5` | Batch API disqualified (29-day retention, excluded from `ZDR`) |
| **130K-token multi-page dossier** | `>100K` tokens | `claude-sonnet-5-5` (instead of `haiku-5-5`) | Avoids `claude-haiku-5-5`'s `5x` price cliff above `100K` tokens |

---

## 4. Decision Tree: Spotting the Exam Trap Fast

```mermaid
---
config:
  htmlLabels: false
  fontFamily: "Arial, sans-serif"
  flowchart:
    padding: 16
---
flowchart TD
    Q{"What extraction bug\nappears in the stem?"} -->|"Junior proposes ReAct\nloop for fixed 5 fields"| W["D1.1: Fixed Python workflow\n+ output_config.format"]
    Q -->|"400 after 5.x upgrade\nwith prefill or temp=0"| A["D5.1: Drop prefill, temp,\nbudget_tokens; use adaptive"]
    Q -->|"400 with output_config\nand citations=True"| C["D6.3: 2-step pipeline\n(cite first, JSON second)"]
    Q -->|"Model invents missing\ntax_id or PO number"| N["D6.3: Nullable schema\n+ other/unclear enum"]
    Q -->|"130K-token docs routed\nto claude-haiku-5-5"| H["D5.2: Avoid >100K 5x\nHaiku cliff; use Sonnet 5.5"]
    Q -->|"50K backlog with ZDR\nrequired by legal"| Z["D2.1: Cannot use Batch API\n(29d, no ZDR); use Realtime"]
```

---

## 5. What `CCDV-F v1.1` Tests Here (Objective Map)

| Objective | How It Shows Up in Extraction | Tempting Wrong Answer |
|---|---|---|
| **D1.1 Workflow vs. Agent** | Fixed steps (`extract -> check math -> insert`) in Python | Autonomous `ClaudeSDKClient` ReAct loop deciding when to check math |
| **D2.1 Realtime vs. Batch** | `50%` off for non-ZDR 24h backlogs (`100K` / `256 MB` ceiling) | Using Batch API for `< 2s` live UI or strict `ZDR` pipelines |
| **D4.2 Failure Isolation** | 3-part closed-loop math retry; fast-fail on absent facts | Retrying `400` errors or retrying when `tax_id` is absent on paper |
| **D5.1 Generation Mechanics** | `thinking={"type": "adaptive"}` + `output_config.effort`; no `temperature` or prefill on `5.x` | Setting `temperature=0.0` for "bitwise determinism" or keeping `"{"` prefill |
| **D5.2 Tier & Price Cliff** | `claude-haiku-5-5` (`<= 100K`) vs. `claude-sonnet-5-5` (`> 100K`) | Sending `130K`-token PDFs to Haiku `5.5` (`5x` price cliff) |
| **D6.3 Structured Output** | `output_config.format`, nullable fields, `"other"`/`"unclear"`, 2-step Citations-then-JSON | Combining `output_config.format` + `citations={"enabled": True}` in one call |

---

## 6. Realistic End-to-End Walkthrough

1. **Select the lane & model:** Check `ZDR` and SLA first. Archived non-ZDR PDFs (`<= 100K` tokens) go to **Message Batches** on `claude-haiku-5-5` in `<= 100K`-item chunks; `ZDR` or live `< 2s` requests use **Realtime**.
2. **Build a `400`-safe request:** Pass `output_config.format` with nullable fields (`["string", "null"]`) and `"other"`/`"unclear"` enums—never `temperature`, prefill, or `citations` in the same call.
3. **Validate deterministically in Python:** Strip any fallback markdown fences, check `abs(subtotal + tax_amount - total_amount) < 0.02`, retry only fixable math/format errors, and accept `null` when a field is absent from the source.
4. **Route & audit:** Auto-commit `>= 0.90` confidence records while routing a **10% stratified sample** across vendors and document types to catch template drift.

---

## 7. Practice Questions (Try Before Peeking!)

### Q1. `400 BadRequestError` After Upgrading an Extraction Service
A team upgrades their invoice extractor to `claude-sonnet-5-5` and enables `output_config={"format": {"type": "json_schema", "schema": ...}}` alongside `citations={"enabled": True}`, `temperature=0.0`, and an assistant prefill `"{"`. Every request fails with `400 BadRequestError`. Which change fixes all three causes of the `400`?

- **A)** Lower `temperature` to `0.01`, keep the assistant prefill `"{"`, and set `stream=False`.
- **B)** Remove `temperature=0.0` and the assistant prefill, and split Citations and structured JSON into a two-step pipeline (Step 1: `citations={"enabled": True}`; Step 2: `output_config.format`).
- **C)** Replace `output_config.format` with `budget_tokens=2048` and retry the `400` errors with exponential backoff.
- **D)** Keep `citations={"enabled": True}` and `output_config.format` together, and switch to `claude-haiku-5-5`.

<details>
<summary>Show Answer & Explanation</summary>

- **Domain & Main Topic:** `D5.1` (Generation Mechanics) & `D6.3` (Structured Output and Defensive Parsing)
- **Why Correct (`B`):** On Claude `4.6+` / `5.x`, assistant prefill returns `400`; on `4.7+` / `5.x`, `temperature` / `top_p` / `top_k` return `400`; and `output_config.format` is incompatible with `citations={"enabled": True}` in a single Messages API call. Splitting into a two-step pipeline (cite first, extract JSON second) while removing `temperature` and prefill resolves all three `400` triggers.
- **Why Other Options Are Incorrect:**
  - **A is wrong:** Both `temperature` (`4.7+`/`5.x`) and assistant prefill (`4.6+`) trigger `400` regardless of value, and `stream=False` does not resolve the `output_config.format` + `citations` conflict.
  - **C is wrong:** Manual `budget_tokens` also returns `400` on `4.7+`/`5.x`, and `400` errors are non-retryable client errors.
  - **D is wrong:** The `output_config.format` + `citations` incompatibility applies across `5.5` models, including `claude-haiku-5-5`.
- **When to Pick Which (Exam Hint):** Whenever a `4.6+`/`5.x` question combines `output_config.format` with `citations`, `temperature`, `budget_tokens`, or assistant prefill, eliminate every option that keeps any of those conflicting parameters in the same call.

</details>

---

### Q2. Stopping Fabricated Tax IDs Without Dropping Schema Enforcement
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

### Q3. Nightly 120,000-Document Backlog Under Strict `ZDR` vs. Non-`ZDR`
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

### Q4. Deterministic Workflow vs. Autonomous Agent for Invoice Math
Every incoming EDI invoice has the same 5 fields (`vendor`, `subtotal`, `tax_amount`, `total_amount`, `tax_id`). Compliance requires verifying `subtotal + tax_amount == total_amount` before inserting into PostgreSQL, with a `< 2s` SLA and an auditable control log. What architecture should you choose?

- **A)** An autonomous `ClaudeSDKClient` ReAct agent with `max_turns=8` and tools for `extract`, `check_math`, and `insert_db`.
- **B)** A deterministic Python workflow: one `output_config.format` extraction call, followed by deterministic Python arithmetic verification and a parameterized SQL insert.
- **C)** Ask Claude in the `system` prompt to double-check its own math before returning JSON, then insert directly.
- **D)** Run two separate LLM calls (extractor + critic) on every invoice to verify arithmetic.

<details>
<summary>Show Answer & Explanation</summary>

- **Domain & Main Topic:** `D1.1` (Architecture and Runtime Selection)
- **Why Correct (`B`):** When the step sequence is fixed and known at design time, a deterministic workflow outperforms an autonomous agent on latency, cost, and auditability—and arithmetic belongs in deterministic Python code, not LLM reasoning.
- **Why Other Options Are Incorrect:**
  - **A is wrong:** Over-agentification adds multiple LLM round-trips and risks non-deterministic tool ordering.
  - **C is wrong:** Self-checked LLM arithmetic is probabilistic and not an auditable financial control.
  - **D is wrong:** Doubles LLM cost and latency to check arithmetic that Python verifies in `< 1 ms`.
- **When to Pick Which (Exam Hint):** Fixed steps with a strict SLA and deterministic arithmetic always call for a **Python workflow**, never an autonomous ReAct loop.

</details>

---

## 8. Self-Check & Exam-Day Memory Hook

### Self-Check Checklist: Schema Validation, Citations, and Batch Trade-Offs
- [ ] I can explain why `output_config.format` guarantees JSON syntax/types, not arithmetic truth.
- [ ] I remember all `4.6+` / `5.x` `400` traps: assistant prefill, `budget_tokens`, `temperature`/`top_p`/`top_k`, and `output_config.format` + `citations` in one call.
- [ ] I know when to use Message Batches (`50%` off, `<= 100K` / `256 MB`, `24h`, **no ZDR**) vs. Realtime.
- [ ] I know Haiku `5.5` has a `5x` price cliff above `100K` tokens.
- [ ] I know when to retry (fixable math/format error) vs. fast-fail (fact absent from source).

**Exam-Day Memory Hook:** *"Use a workflow for fixed steps, `output_config` for strict JSON shape, Python for arithmetic, nullable fields for missing values, the Batches API for non-ZDR backlogs, and a two-step pipeline when you need both Citations and JSON."*
