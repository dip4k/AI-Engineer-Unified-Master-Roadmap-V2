# 🌐 Deep-Dive Scenario: Surface Boundaries, Cloud Parity & Model Lifecycle (`CCDV-F v1.1`)

> 🔗 **Cross-Domain Synthesis:** Unifies `S07` (`D2.2`, `D2.4`) and `S08` (`D2.3`, `D5.2`) in [`Scenarios.md`](./Scenarios.md)—covering **how instructions behave across surfaces**, **what features break on Amazon Bedrock / Google Vertex AI / Microsoft Foundry**, and **how to pin and migrate models safely before retirement** with Python 3.12+ examples.

---

## 1. The Big Picture (In Plain English)

Code that passes every test on the **first-party (`1P`) Anthropic Application Programming Interface (`API`)** can fail immediately with Hypertext Transfer Protocol (`HTTP`) `400` when pointed at **Microsoft Foundry**, or behave differently when a prompt pasted from `claude.ai` is moved into a raw Messages API backend. Meanwhile, using a floating model alias in a regulated pipeline can silently shift output formatting overnight. `CCDV-F v1.1` tests **application boundaries (`D2.2`)**, **cloud parity (`D2.4`)**, and **Software Development Lifecycle (`SDLC`) model lifecycle (`D2.3`, `D5.2`)**.

**Everyday Analogy — Regional Power Outlets & Building Codes:**
Your laptop works right out of the box in your home office (`1P Anthropic API`), but plugging the exact same adapter into an enterprise hospital outlet (`Microsoft Foundry` or `Vertex AI`) without checking voltage and local building codes (`cloud feature parity` and Virtual Private Cloud (`VPC`) residency) trips the breaker (`HTTP 400`).

- **Domains Tested (`CCDV-F v1.1`):**
  - **Domain 2 (`20%`):** `D2.2` (Application boundary & surface behavior), `D2.3` (Model pinning, prompt versioning, `SDLC`), `D2.4` (Cloud parity & `400` feature rejections)
  - **Domain 5 (`12%`):** `D5.2` (Planning for model releases & retirements with regression evals)

### Top 3 `CCDV-F v1.1` Mistakes to Watch Out For
1. **Using `1P`-only beta features on Microsoft Foundry:** Files API (`beta.files`), Agent Skills, dynamic filtering, and programmatic tool calling are rejected with **`HTTP 400`** on Microsoft Foundry (and Managed Agents is unavailable on Foundry and Vertex AI).
2. **Using floating model aliases in regulated or Continuous Integration (`CI`) pipelines:** Always pin an **exact dated model ID** in production and `CI` so a silent upstream update cannot break downstream parsers or audit trails.
3. **Treating `claude.ai` / Claude Code conveniences as Messages API defaults:** In the raw Messages API, **your application owns** session history, tool execution, and Personally Identifiable Information (`PII`) boundaries—nothing persists unless you send it.

---

## 2. Key Terms Explained Simply (Focused on Real Use Cases)

| Term | Plain-English Meaning | Why It Matters in Production |
|---|---|---|
| **Surface Boundary** | The line between what Anthropic manages (`claude.ai` Projects, Claude Code `CLAUDE.md`) vs. what *your code* manages (stateless Messages API). | In the raw Messages API, your backend must send full history, strip `PII` before logging, and never trust client-supplied `system` prompts. |
| **First-Party (`1P`) API vs. Cloud Endpoints** | Calling `api.anthropic.com` directly vs. calling Claude hosted on Amazon Bedrock, Google Vertex AI, or Microsoft Foundry. | Cloud endpoints satisfy regional `VPC` and billing requirements, but some `1P` betas lag or are unsupported (`HTTP 400`). |
| **Microsoft Foundry `400` Parity Gap** | Specific `1P` features rejected by Microsoft Foundry: Files API (`beta.files`), Agent Skills, dynamic filtering, programmatic tool calling, and Managed Agents. | Porting a `1P` app to Foundry requires sending inline base64/text documents and standard tool schemas instead. |
| **Model Pinning** | Hardcoding or configuring an exact dated model snapshot (for example, `claude-sonnet-5-5-20260929`) instead of a floating alias. | Guarantees reproducible outputs in `CI` and regulated audits until you intentionally run a migration. |
| **Model Retirement Lifecycle** | Tracking deprecation and retirement dates (for example, `claude-sonnet-4-5-20250929` retired `2026-11-30`; `claude-opus-4-5-20251101` retires `2027-01-22`). | Prevents sudden production outages when an older snapshot reaches end-of-life. |
| **Golden-Set Regression Gate** | Running your pinned test suite before and after switching `CLAUDE_PINNED_MODEL` to verify schema, refusal, and latency parity. | Catches subtle behavior shifts (such as `4.7+`/`5.x` rejecting `temperature=0.0` or `budget_tokens`) before users see them. |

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
    Surf -->|"Claude Code / CLI"| CC["Reads CLAUDE.md,\n.claude/rules, settings.json\n& runs local tools"]
    Surf -->|"Raw Messages API"| API["Stateless: App owns\nhistory, tools & boundary"]
    API --> Cloud{"Target Cloud?"}
    Cloud -->|"1P Anthropic API"| P1["Full parity: Managed Agents,\nFiles API, Skills, Batches"]
    Cloud -->|"Vertex AI / Bedrock"| VB["No Managed Agents on Vertex;\nBedrock AgentCore Preview"]
    Cloud -->|"Microsoft Foundry"| MF["No Managed Agents; 400 on\nFiles API, Skills, PTC"]
```

### Step-by-Step Walkthrough of Porting & Lifecycle Governance
1. **Check the surface (`D2.2`):** If you are running on the raw Messages API, build explicit state management, `PII` redaction, and server-side `system` prompt ownership—do not expect `CLAUDE.md` or automatic memory.
2. **Check target cloud parity (`D2.4`):** Before enabling `beta.files`, Agent Skills, or Managed Agents, confirm whether your app runs on `1P` API, Bedrock, Vertex AI, or Microsoft Foundry.
3. **Pin and version everything (`D2.3`):** Store `CLAUDE_PINNED_MODEL` in config, version prompts in Git alongside code, and migrate models only after passing golden-set evals (`D5.2`).

---

## 4. Usage Flow 1: Cloud-Portable Client & Inline Fallback (`D2.4`)

**Use Case:** An app originally written for `1P` Anthropic API (`beta.files`) must run on **Microsoft Foundry** without triggering `HTTP 400`.

### Complete Python 3.12+ Portable Document Call

```python
import base64
import os
from typing import Any
from anthropic import Anthropic

# Pin exact dated model ID in config/environment—never use floating aliases in prod/CI.
PINNED_MODEL = os.environ.get("CLAUDE_PINNED_MODEL", "claude-sonnet-5-5-20260929")


def build_cloud_portable_document_message(pdf_bytes: bytes, question: str) -> list[dict[str, Any]]:
    """Send inline base64 PDF so the request works on 1P, Bedrock, Vertex, AND Microsoft Foundry."""
    encoded_pdf = base64.standard_b64encode(pdf_bytes).decode("ascii")
    return [
        {
            "role": "user",
            "content": [
                {
                    "type": "document",
                    "source": {
                        "type": "base64",
                        "media_type": "application/pdf",
                        "data": encoded_pdf,
                    },
                },
                {"type": "text", "text": question},
            ],
        }
    ]


def call_portable(client: Anthropic, pdf_bytes: bytes, question: str) -> str:
    """Invoke Claude without 1P-only beta headers so Microsoft Foundry never returns 400."""
    response = client.messages.create(
        model=PINNED_MODEL,
        max_tokens=1024,
        # Avoid 1P-only betas (files-api, agent-skills, programmatic-tool-calling) on Foundry.
        messages=build_cloud_portable_document_message(pdf_bytes, question),
    )
    return "".join(b.text for b in response.content if b.type == "text")
```

**Sample `HTTP 400` cloud-parity error when calling Files API on Microsoft Foundry:**
```json
{
  "type": "error",
  "error": {
    "type": "invalid_request_error",
    "message": "files-api-2025-04-14 is not supported on this endpoint."
  }
}
```

---

## 5. Usage Flow 2: Safe Model-Upgrade Migration Checklist (`D2.3`, `D5.2`)

**Use Case:** Migrating a regulated extraction service off a retiring snapshot onto `claude-sonnet-5-5-20260929`.

1. **Audit deprecated parameters first:** Remove `temperature=0.0`, `budget_tokens`, and assistant prefill (`{"role": "assistant", "content": "{"}`), all of which return `HTTP 400` on `4.6+`/`5.x`.
2. **Adopt `thinking={"type": "adaptive"}` + `output_config={"effort": ...}`:** Tune `effort` (`"low"`, `"medium"`, `"high"`, `"max"`) per task complexity.
3. **Run the pinned golden-set eval (`pass^k` + stratified cohorts):** Compare schema validity, refusal rate, and tail latency before updating `CLAUDE_PINNED_MODEL` in production.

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
    Q{"What surface or parity\nissue appears in stem?"} -->|"400 on Microsoft Foundry\nwith Files API or Skills"| S1["D2.4: Drop 1P-only betas;\nsend inline base64/text +\nstandard tools"]
    Q -->|"App expects Messages API\nto remember CLAUDE.md"| S2["D2.2: Messages API is\nstateless; app owns state\nand system boundary"]
    Q -->|"Browser sends system\nprompt directly to API"| S3["D2.2: Never trust client\nsystem prompts; enforce\nboundary on backend"]
    Q -->|"Regulated output shifts\nafter unannounced update"| S4["D2.3/D5.2: Pin dated model\nID + Git prompts + run\ngolden-set evals"]
```

---

## 7. Practice Questions (Try Before Peeking!)

### Q1. `HTTP 400` When Porting a `1P` App to Microsoft Foundry
An application working on the first-party Anthropic API uses `beta.files` (Files API) and Agent Skills. When pointed at **Microsoft Foundry**, requests fail with `HTTP 400`. What is the cause and fix?

- **A)** Increase `max_tokens` and retry the `400` with exponential backoff.
- **B)** Microsoft Foundry rejects `1P`-only features (Files API, Agent Skills, dynamic filtering, programmatic tool calling) with `400`; pass document content inline/base64 and use standard tool definitions, or run on `1P` API.
- **C)** Add `temperature=0.0` so Foundry disables strict validation.
- **D)** Switch the Foundry endpoint to `Managed Agents`.

<details>
<summary>Show Answer & Explanation</summary>

- **Domain & Main Topic:** `D2.2` & `D2.4` (Application Boundary & Cloud Parity)
- **Why Correct (`B`):** Microsoft Foundry does not support Files API, Agent Skills, dynamic filtering, programmatic tool calling, or Managed Agents—returning `HTTP 400`. Passing documents inline and using standard tools restores compatibility.
- **Why Other Options Are Incorrect:**
  - **A is wrong:** `400` feature rejections never succeed on retry.
  - **C is wrong:** `temperature=0.0` triggers `HTTP 400` on `4.7+`/`5.x` and does not enable unsupported features.
  - **D is wrong:** Managed Agents is also unavailable on Microsoft Foundry.
- **When to Pick Which (Exam Hint):** When Microsoft Foundry returns `400` on Files API, Skills, or Managed Agents, you are hitting a **cloud parity gap**—switch to inline content and standard self-hosted tools.

</details>

---

### Q2. Preventing Silent Drift in a Regulated Pipeline
A compliance pipeline uses a floating model alias and stores prompts in an unversioned admin `UI`. After an unannounced upstream model update, JavaScript Object Notation (`JSON`) formatting and refusal rates shift. What `SDLC` controls prevent this?

- **A)** Pin an **exact dated model ID** in config, version prompts in Git alongside code, and gate every model migration behind **golden-set regression evaluations**.
- **B)** Set `temperature=0.0` on `claude-sonnet-5-5` so outputs never change across model releases.
- **C)** Remove all `system` prompts so model updates have nothing to interpret.
- **D)** Switch to `claude-haiku-5-5` with `130K`-token prompts.

<details>
<summary>Show Answer & Explanation</summary>

- **Domain & Main Topic:** `D2.3` & `D5.2` (`SDLC` Configuration & Release Planning)
- **Why Correct (`A`):** Explicit model pinning prevents unannounced shifts, Git prompt versioning ties behavior to testable releases, and golden-set regression evals catch behavioral drift before production cutover.
- **Why Other Options Are Incorrect:**
  - **B is wrong:** `temperature=0.0` returns `HTTP 400` on `4.7+`/`5.x` and does not make different model versions identical.
  - **C is wrong:** Removing system prompts destroys task specification.
  - **D is wrong:** Hits Haiku `5.5`'s `>100K` `5x` price cliff without solving release governance.
- **When to Pick Which (Exam Hint):** Regulated or `CI` pipelines migrating across model versions need a **pinned dated model ID, versioned prompts, and a golden-set regression gate**.

</details>

---

### Q3. Owning the Application Boundary on the Raw Messages API
A web app forwards a JSON payload from the browser—including `system` instructions and full conversation `messages`—directly to `client.messages.create()`. A security review flags this as a critical defect. Why?

- **A)** On the stateless Messages API, **your backend owns the application boundary**: trusting client-supplied `system` prompts lets users overwrite safety/policy rules and leak `PII`.
- **B)** The Messages API automatically loads `CLAUDE.md` to override the browser's `system` prompt.
- **C)** `messages` cannot contain more than 1 turn on the Messages API.
- **D)** `ZDR` automatically sanitizes browser-supplied `system` prompts.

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

## 8. Self-Check & Exam-Day Memory Hook

- [ ] I know the Messages API is stateless (unlike `claude.ai` / Claude Code)—my backend owns history, `system` prompts, and `PII` boundaries.
- [ ] I know Microsoft Foundry rejects Files API, Agent Skills, dynamic filtering, programmatic tool calling, and Managed Agents (`HTTP 400`).
- [ ] I pin dated model IDs, version prompts in Git, and run golden-set evals before migrating off retiring models.

**Exam-Day Memory Hook:** *"The Messages API is stateless, so own `system` and state on the backend, pin dated model snapshots, gate upgrades with golden evaluations, and verify cloud-provider parity before relying on first-party (`1P`) beta headers."*
