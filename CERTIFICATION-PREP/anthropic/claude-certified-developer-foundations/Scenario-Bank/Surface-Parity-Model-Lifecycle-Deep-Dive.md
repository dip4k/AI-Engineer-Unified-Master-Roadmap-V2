# 🌐 Deep-Dive Scenario: Surface Boundaries, Cloud Parity & Model Lifecycle (`CCDV-F v1.1`)

> 🔗 **Cross-Domain Synthesis:** Unifies `S07` (`D2.2`, `D2.4`) and `S08` (`D2.3`, `D5.2`)—covering **how instructions behave across surfaces**, **what features break on Bedrock / Vertex AI / Microsoft Foundry**, and **how to pin and migrate models safely before retirement**.

---

## 1. The Big Picture (In Plain English)

Code that passes every test on the **first-party (`1P`) Anthropic API** can fail immediately with `HTTP 400` when pointed at **Microsoft Foundry**, or behave differently when pasted from `claude.ai` into a raw Messages API app. Meanwhile, using a floating model alias in a regulated pipeline can silently change output formatting overnight. `CCDV-F v1.1` tests **application boundaries (`D2.2`)**, **cloud parity (`D2.4`)**, and **SDLC model lifecycle (`D2.3`, `D5.2`)**.

**Everyday Analogy — Regional Power Outlets & Building Codes:**
Your laptop works great in your home office (`1P Anthropic API`), but plugging the same adapter into an enterprise hospital outlet (`Microsoft Foundry` or `Vertex AI`) without checking voltage and local building codes (`cloud feature parity` and `VPC residency`) trips the breaker (`HTTP 400`).

- **Domains Tested (`CCDV-F v1.1`):**
  - **Domain 2 (`20%`):** `D2.2` (Application boundary & surface behavior), `D2.3` (Model pinning, prompt versioning, SDLC), `D2.4` (Cloud parity & `400` feature rejections)
  - **Domain 5 (`12%`):** `D5.2` (Planning for model releases & retirements with regression evals)

### Top 3 `CCDV-F v1.1` Mistakes to Watch Out For
1. **Using `1P`-only beta features on Microsoft Foundry:** Files API (`beta.files`), Agent Skills, dynamic filtering, and programmatic tool calling are rejected with **`400`** on Microsoft Foundry.
2. **Using floating model aliases in regulated or CI pipelines:** Always pin an **exact dated model ID** in production/CI so a silent upstream update cannot break downstream parsers or audit trails.
3. **Treating `claude.ai` / Claude Code conveniences as Messages API defaults:** In the raw Messages API, **your application owns** session history, tool execution, and what crosses the application boundary—nothing persists unless you send it.

---

## 2. Surface Boundary & Cloud Parity Map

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

---

## 3. Core Design Rules (`D2.2`, `D2.3`, `D2.4`, `D5.2`)

1. **Design for stateless Messages API boundaries (`D2.2`):**
   Unlike `claude.ai` Projects or Claude Code (which automatically load `CLAUDE.md`, memory, and built-in tools), the Messages API is **stateless**. Your backend controls what crosses the boundary: strip PII before logging, never trust client-supplied `system` prompts, and pass full conversation state explicitly.
2. **Pin model IDs and test upgrades against golden sets (`D2.3`, `D5.2`):**
   Pin exact model versions in config/CI, track prompt versions alongside code in Git, and run your golden-set regression suite (checking `output_config.format`, `thinking={"type": "adaptive"}`, and no `temperature`/prefill regressions) before cutting over to a new model release.
   ```python
   # Pin exact model ID from environment/config (never hardcode floating aliases in prod)
   MODEL_ID = os.environ["CLAUDE_PINNED_MODEL"]  # e.g., "claude-sonnet-5-5-20260929"
   ```
   ```json
   // Sample 400 cloud-parity error when calling Files API or Agent Skills on Microsoft Foundry:
   {"type": "error", "error": {"type": "invalid_request_error", "message": "files-api-2025-04-14 is not supported on this endpoint."}}
   ```
3. **Check cloud parity before choosing `1P`-only features (`D2.4`):**
   If deployment targets **Microsoft Foundry**, avoid Files API, Agent Skills, dynamic filtering, and programmatic tool calling (send inline base64/text and standard tool definitions instead).

---

## 4. Practice Questions (Try Before Peeking!)

### Q1. `HTTP 400` When Porting a `1P` App to Microsoft Foundry
An application working on the first-party Anthropic API uses `beta.files` (Files API) and Agent Skills. When pointed at **Microsoft Foundry**, requests fail with `HTTP 400`. What is the cause and fix?

- **A)** Increase `max_tokens` and retry the `400` with exponential backoff.
- **B)** Microsoft Foundry rejects `1P`-only features (Files API, Agent Skills, dynamic filtering, programmatic tool calling) with `400`; pass document content inline/base64 and use standard tool definitions, or run on `1P` API.
- **C)** Add `temperature=0.0` so Foundry disables strict validation.
- **D)** Switch the Foundry endpoint to `Managed Agents`.

<details>
<summary>Show Answer & Explanation</summary>

- **Domain & Main Topic:** `D2.2` & `D2.4` (Application Boundary & Cloud Parity)
- **Why Correct (`B`):** Microsoft Foundry does not support Files API, Agent Skills, dynamic filtering, programmatic tool calling, or Managed Agents—returning `400`. Passing documents inline and using standard tools restores compatibility.
- **Why Other Options Are Incorrect:**
  - **A is wrong:** `400` feature rejections never succeed on retry.
  - **C is wrong:** `temperature=0.0` triggers `400` on `4.7+`/`5.x` and does not enable unsupported features.
  - **D is wrong:** Managed Agents is also unavailable on Microsoft Foundry.
- **When to Pick Which (Exam Hint):** When Microsoft Foundry returns `400` on Files API, Skills, or Managed Agents, you are hitting a **cloud parity gap**—switch to inline content and standard self-hosted tools.

</details>

---

### Q2. Preventing Silent Drift in a Regulated Pipeline
A compliance pipeline uses a floating model alias and stores prompts in an unversioned admin UI. After an unannounced upstream model update, JSON formatting and refusal rates shift. What SDLC controls prevent this?

- **A)** Pin an **exact dated model ID** in config, version prompts in Git alongside code, and gate every model migration behind **golden-set regression evaluations**.
- **B)** Set `temperature=0.0` on `claude-sonnet-5-5` so outputs never change across model releases.
- **C)** Remove all `system` prompts so model updates have nothing to interpret.
- **D)** Switch to `claude-haiku-5-5` with `130K`-token prompts.

<details>
<summary>Show Answer & Explanation</summary>

- **Domain & Main Topic:** `D2.3` & `D5.2` (SDLC Configuration & Release Planning)
- **Why Correct (`A`):** Explicit model pinning prevents unannounced shifts, Git prompt versioning ties behavior to testable releases, and golden-set regression evals catch behavioral drift before production cutover.
- **Why Other Options Are Incorrect:**
  - **B is wrong:** `temperature=0.0` returns `400` on `4.7+`/`5.x` and does not make different model versions identical.
  - **C is wrong:** Removing system prompts destroys task specification.
  - **D is wrong:** Hits Haiku `5.5`'s `>100K` `5x` price cliff without solving release governance.
- **When to Pick Which (Exam Hint):** Regulated or CI pipelines migrating across model versions need a **pinned dated model ID, versioned prompts, and a golden-set regression gate**.

</details>

---

## 5. Self-Check & Exam-Day Memory Hook

- [ ] I know the Messages API is stateless (unlike `claude.ai` / Claude Code)—my app owns history and boundaries.
- [ ] I know Microsoft Foundry rejects Files API, Agent Skills, dynamic filtering, programmatic tool calling, and Managed Agents.
- [ ] I pin dated model IDs, version prompts in Git, and run golden-set evals before model upgrades.

**Exam-Day Memory Hook:** *"The Messages API is stateless, so pin dated model snapshots, gate upgrades with golden evaluations, and verify cloud-provider parity before relying on first-party (`1P`) beta headers."*
