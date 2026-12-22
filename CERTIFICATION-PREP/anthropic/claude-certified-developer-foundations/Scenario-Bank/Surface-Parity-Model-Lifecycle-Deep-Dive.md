# 🌐 Deep-Dive Scenario: Surface Boundaries, Cloud Parity & Model Lifecycle (`CCDV-F v1.1`)

> 🔗 **Cross-Domain Synthesis:** Unifies `S07` (`D2.2`, `D2.4`) and `S08` (`D2.3`, `D5.2`) in [`Scenarios.md`](./Scenarios.md)—covering **how instructions behave across surfaces**, **what features break on Amazon Bedrock / Google Vertex AI / Microsoft Foundry**, and **how to pin and migrate models safely before retirement** with Python 3.12+ examples.

---

## 1. The Big Picture (In Plain English)

Code that passes on the **first-party (`1P`) Anthropic API** can fail instantly in other environments:
- **☁️ Cloud parity (`D2.4`):** Calling unsupported `1P` beta features on **Microsoft Foundry** triggers Hypertext Transfer Protocol (`HTTP`) `400`.
- **🧱 Surface boundary (`D2.2`):** Prompts copied from `claude.ai` or Claude Code behave differently in a stateless Messages API backend.
- **📌 Model lifecycle (`D2.3`, `D5.2`):** Floating model aliases can shift output formatting overnight in regulated Software Development Lifecycle (`SDLC`) pipelines.

**Everyday Analogy — Regional Power Outlets & Building Codes:**
Your laptop works right out of the box in your home office (`1P Anthropic API`), but plugging the exact same adapter into an enterprise hospital outlet (`Microsoft Foundry` or `Vertex AI`) without checking voltage and local building codes (`cloud feature parity` and Virtual Private Cloud (`VPC`) residency) trips the breaker (`HTTP 400`).

- **Domains Tested (`CCDV-F v1.1`):**
  - **Domain 2 (`20%`):** `D2.2` (Application boundary & surface behavior), `D2.3` (Model pinning, prompt versioning, `SDLC`), `D2.4` (Cloud parity & `400` feature rejections)
  - **Domain 5 (`12%`):** `D5.2` (Planning for model releases & retirements with regression evals)

### Top 3 `CCDV-F v1.1` Mistakes to Watch Out For
1. **Using `1P`-only beta features on Microsoft Foundry:** Files API (`beta.files`), Agent Skills, dynamic filtering, and programmatic tool calling return **`HTTP 400`** on Microsoft Foundry (and Managed Agents is unavailable on Foundry and Vertex AI).
2. **Using floating model aliases in regulated or Continuous Integration (`CI`) pipelines:** Always pin an **exact dated model ID** in production and `CI` so silent upstream updates cannot break downstream parsers or audit trails.
3. **Treating `claude.ai` / Claude Code conveniences as Messages API defaults:** In the raw Messages API, **your backend owns** session history, `system` prompts, tool execution, and Personally Identifiable Information (`PII`) boundaries.

---

## 2. Core Terminology & Study-Guide Anchor

- **Authoritative References:** See the [D2 Applications & Integration Study Guide](../Domain-Study-Guides/D2-Applications-and-Integration.md) for the full cloud-provider parity matrix, `1P` beta headers, and `SDLC` pinning controls; the [D5 Model Selection Study Guide](../Domain-Study-Guides/D5-Model-Selection-and-Optimization.md) for model retirement planning (`D5.2`); and [Quick-Reference.md](../Cheat-Sheets/Quick-Reference.md) for deprecated parameters (`temperature=0.0`, `budget_tokens`, assistant prefill).
- **Related Scenarios:** See `S07` and `S08` in [`Scenarios.md`](./Scenarios.md) for focused single-domain drills.

---

## 3. How the System Works (Surface & Cloud Parity Map)

```mermaid
---
config:
  htmlLabels: false
  fontFamily: "Arial, sans-serif"
  flowchart:
    padding: 16
---
flowchart TD
    App["Production Claude App"] --> Surf{"Which Surface?"}
    Surf -->|"Claude Code / CLI"| CC["Reads CLAUDE.md,\n.claude/rules,\nsettings.json & tools"]
    Surf -->|"Raw Messages API"| API["Stateless: App owns\nhistory, tools & boundary"]
    API --> Cloud{"Target Cloud?"}
    Cloud -->|"1P Anthropic API"| P1["Full parity:\nManaged Agents, Files,\nSkills, Batches"]
    Cloud -->|"Vertex AI / Bedrock"| VB["No Managed Agents on\nVertex; Bedrock Preview"]
    Cloud -->|"Microsoft Foundry"| MF["No Managed Agents;\n400 on Files, Skills,\nPTC"]
```

1. **Enforce the surface boundary (`D2.2`):** On the raw Messages API, construct `system` prompts, state management, and `PII` redaction strictly on your backend—never trust client-supplied `system` instructions.
2. **Verify target cloud parity (`D2.4`):** Before enabling `beta.files`, Agent Skills, or Managed Agents, confirm support on `1P` API, Bedrock, Vertex AI, or Microsoft Foundry.
3. **Pin, version, and gate upgrades (`D2.3`, `D5.2`):** Store `CLAUDE_PINNED_MODEL` in config, version prompts in Git, and gate migrations behind golden-set evaluations.

---

## 4. Usage Flow 1: Cloud-Portable Inline Document Fallback (`D2.4`)

**Scenario Delta:** To port a `1P` document-analysis app (`beta.files`) onto **Microsoft Foundry** without triggering `HTTP 400` (`invalid_request_error`), replace the Files API reference with an inline base64 `document` block and a pinned model ID.

```python
import base64
import os
from anthropic import Anthropic

PINNED_MODEL = os.environ.get("CLAUDE_PINNED_MODEL", "claude-haiku-5-5")


def call_portable_pdf(client: Anthropic, pdf_bytes: bytes, question: str) -> str:
    """Send inline base64 PDF without 1P-only betas so Foundry never returns 400."""
    encoded_pdf = base64.standard_b64encode(pdf_bytes).decode("ascii")
    response = client.messages.create(
        model=PINNED_MODEL,
        max_tokens=1024,
        messages=[{
            "role": "user",
            "content": [
                {"type": "document", "source": {"type": "base64", "media_type": "application/pdf", "data": encoded_pdf}},
                {"type": "text", "text": question},
            ],
        }],
    )
    # Filter by block.type because ThinkingBlock may precede TextBlock.
    return "".join(block.text for block in response.content if block.type == "text")
```

See the [D2 Study Guide](../Domain-Study-Guides/D2-Applications-and-Integration.md) for the complete cloud-provider feature matrix.

---

## 5. Usage Flow 2: Safe Model-Upgrade Migration Checklist (`D2.3`, `D5.2`)

**Scenario Delta:** Migrating a regulated extraction service off a retiring snapshot onto `claude-sonnet-5-5` (or `claude-haiku-5-5` for high-volume extraction under `100K` tokens):

1. **Audit deprecated parameters first:** Remove `temperature=0.0`, `budget_tokens`, and assistant prefill (`{"role": "assistant", "content": "{"}`), all of which return `HTTP 400` on `4.6+`/`5.x`.
2. **Adopt `thinking={"type": "adaptive"}` + `output_config={"effort": ...}`:** Tune `effort` (`"low"`, `"medium"`, `"high"`, `"max"`) per task complexity.
3. **Run the pinned golden-set eval (`pass^k` + stratified cohorts):** Compare schema validity, refusal rate, and tail latency before updating `CLAUDE_PINNED_MODEL` in production.

---

## 6. Practice Questions (Try Before Peeking!)

### Q1. Porting a `1P` App With `beta.files` and `temperature=0.0` to Microsoft Foundry
An older `1P` extraction service uses `beta.files` (Files API), `temperature=0.0`, and a floating model alias. When migrating to **Microsoft Foundry** on `claude-sonnet-5-5`, requests fail with `HTTP 400`. What combination of fixes restores compatibility and release governance?

- **A)** Increase `max_tokens` and retry the `HTTP 400` with exponential backoff.
- **B)** Drop `beta.files` in favor of inline base64/text content, remove `temperature=0.0`, pin an explicit dated model ID in config, and gate the cutover on golden-set evals.
- **C)** Switch the Foundry endpoint to `Managed Agents` so `beta.files` is supported.
- **D)** Move the prompt into a root `CLAUDE.md` file so Foundry loads it automatically.

<details>
<summary>Show Answer & Explanation</summary>

- **Domain & Main Topic:** `D2.3`, `D2.4`, & `D5.2` (Cloud Parity, `SDLC` Pinning & Model Migration)
- **Why Correct (`B`):** Microsoft Foundry rejects `1P`-only Files API requests with `HTTP 400`, `4.7+`/`5.x` models reject `temperature=0.0` with `HTTP 400`, and pinning an explicit model ID plus running golden-set evals prevents silent migration regressions.
- **Why Other Options Are Incorrect:**
  - **A is wrong:** `HTTP 400` invalid-request errors never succeed on retry.
  - **C is wrong:** Managed Agents is unavailable on Microsoft Foundry.
  - **D is wrong:** The Messages API and Foundry endpoints do not read `CLAUDE.md`.
- **When to Pick Which (Exam Hint):** When Foundry returns `400`, check for `1P`-only betas (`beta.files`, Skills, programmatic tool calling) and deprecated `4.6+`/`5.x` parameters (`temperature=0.0`, `budget_tokens`, assistant prefill).

</details>

---

### Q2. Owning the Application Boundary on the Raw Messages API
A web app forwards a `JSON` payload from the browser—including `system` instructions and full conversation `messages`—directly to `client.messages.create()`. A security review flags this as a critical defect. Why?

- **A)** On the stateless Messages API, **your backend owns the application boundary**: trusting client-supplied `system` prompts lets users overwrite safety/policy rules and leak `PII`.
- **B)** The Messages API automatically loads `CLAUDE.md` to override the browser's `system` prompt.
- **C)** `messages` cannot contain more than 1 turn on the Messages API.
- **D)** Zero Data Retention (`ZDR`) automatically sanitizes browser-supplied `system` prompts.

<details>
<summary>Show Answer & Explanation</summary>

- **Domain & Main Topic:** `D2.2` (Application Boundary & Surface Behavior)
- **Why Correct (`A`):** Unlike `claude.ai` or Claude Code, the raw Messages API is stateless and executes whatever `system` and `messages` your server sends; `system` prompts and access checks must be constructed server-side.
- **Why Other Options Are Incorrect:**
  - **B is wrong:** The raw Messages API does not read `CLAUDE.md`.
  - **C is wrong:** Multi-turn conversations are passed explicitly in `messages`.
  - **D is wrong:** `ZDR` governs data retention, not prompt integrity.
- **When to Pick Which (Exam Hint):** Construct `system` prompts, tool permissions, and `PII` scrubbing **strictly on your backend**—never accept them from untrusted clients.

</details>

---

## 7. Self-Check & Exam-Day Memory Hook

**Exam-Day Memory Hook:** *"The raw Messages API is stateless, so own `system` prompts, history, and `PII` boundaries on your backend; pin dated model snapshots and gate migrations with golden-set evals; and strip `1P`-only betas (`beta.files`, Skills, Managed Agents) plus deprecated parameters (`temperature=0.0`, `budget_tokens`, prefill) when targeting Microsoft Foundry."*
