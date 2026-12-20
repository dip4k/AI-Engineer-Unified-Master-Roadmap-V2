# Runtime Guardrails, Threat Defense, Exfiltration Triad & Enterprise Identity — Cross-Domain Deep Dive (`D7.1`–`D7.3`)

- **Certification Track:** Claude Certified Developer – Professional (`CCDV-P v1.0`, Domain 7: `11%` exam weight)
- **Verified Named Skills (`v1.0`):** `Runtime Guardrail Systems` (`D7.1`) · `Threat Defense and Adversarial Testing for Agentic Systems` (`D7.2`) · `Identity, Secrets, and Audit at Scale` (`D7.3`)
- **Cross-References:** [D7 Domain Study Guide](../Domain-Study-Guides/D7-Runtime-Guardrails-Security.md) · [Production Diagnostics (`cert_diagnostics.py`)](../cert_diagnostics.py) · [CCDV-P Scenario Bank (`S17`–`S18`)](./Scenarios.md)

---

## 1. Why This Matters: A "Please Don't Steal" Sign Is Never a Lock

Picture a bank that stores customer records and cash inside a vault. No serious bank protects that vault by taping a polite sign to the door that reads *"CRITICAL: Please do not hand cash to strangers."* Instead, the bank builds physical walls, dual-key locks that require two authorized people to open the vault together, identity badges that expire at the end of a shift, and tamper-evident security cameras that record every entry.

Now imagine an airport. Even after a passenger passes the front desk, security checkpoints still inspect bags at the gate, restrict which doors open to the tarmac, and require boarding-pass checks before stepping onto the plane. No single check is trusted to be perfect, so independent checkpoints sit in sequence—a strategy engineers call **defense in depth**.

Large Language Model (`LLM`) applications need that exact mindset. A system prompt is like a polite sign on a vault door: it guides the model's normal behavior, which is genuinely useful, yet it is **probabilistic** rather than a hard security boundary. When an agent reads untrusted emails, support tickets, or web pages, a clever attacker can slip hidden instructions inside that text—an attack known as **indirect prompt injection**. If you assume the model will eventually fall for a convincing injection, your architecture stops relying on prompt wording and starts enforcing **deterministic** checks in regular code *outside* the model.

> **Core Invariant:** Prompts advise; code enforces. Every irreversible action, tenant boundary, credential exchange, and external communication channel must be protected by deterministic controls outside the language model.

---

## 2. Visual Mental Models

### 2.1 The Exfiltration Triad & Deterministic Breakpoints

Data exfiltration happens most reliably when three conditions overlap in the same agent session. Breaking **any one** of these three legs in deterministic code neutralizes the theft even if the model is completely fooled by prompt injection.

```mermaid
---
config:
  htmlLabels: false
  fontFamily: "Arial, sans-serif"
  flowchart:
    padding: 16
---
flowchart TD
    A["Leg 1: Private Data\n(CRM / DB / Secrets)"] --> Triad["Exfiltration Triad\n(All 3 Active Together)"]
    B["Leg 2: Untrusted Input\n(Email / Ticket / Web)"] --> Triad
    C["Leg 3: External Send\n(Email / Webhook / API)"] --> Triad
    A --> B1["Break 1: Tenant Scope\n(Match Session ID)"]
    B --> B2["Break 2: Quarantine\n(allowed_tools=[])"]
    C --> B3["Break 3: Egress Gate\n(Allowlist + HITL)"]
    B1 --> Safe["Attack Defused\n(Outside the Model)"]
    B2 --> Safe
    B3 --> Safe
```

### 2.2 Layered Defense-in-Depth Runtime Guardrail Pipeline

Instead of betting your entire security posture on one filter, pass every request and tool call through independent checkpoints from ingress to audit log.

```mermaid
---
config:
  htmlLabels: false
  fontFamily: "Arial, sans-serif"
  flowchart:
    padding: 16
---
flowchart TD
    Req["Incoming Request\n(Untrusted Content)"] --> L1["Layer 1: Input Filter\n& PII Redactor"]
    L1 --> L2["Layer 2: Quarantine\nSubagent (No Tools)"]
    L2 --> Model["Claude Model\n(Least-Privilege Role)"]
    Model --> L3["Layer 3: PreToolUse\nHook (Fail Closed)"]
    L3 -->|"Violates Policy"| Deny["Block Tool Call\n(Exit 2 + Audit Log)"]
    L3 -->|"Policy Passes"| L4["Layer 4: HITL Gate\n(Irreversible Actions)"]
    L4 -->|"Approved"| L5["Layer 5: Sandbox Exec\n(No Egress / Metadata)"]
    L5 --> L6["Layer 6: Output Filter\n& Tamper-Evident Log"]
```

---

## 3. Core Concepts: From Simple to Production

### 3.1 Layered Runtime Guardrail Systems (`D7.1`)

Think of runtime guardrails as the deterministic safety harness wrapped around your agent. Each layer catches a distinct class of failure without relying on the model to police itself.

1. **Input and Output Filtering:** Inspect incoming user prompts and outgoing model responses for policy violations, prompt-injection signatures, or prohibited data formats before they reach the next system component.
2. **Personally Identifiable Information (`PII`) Redactors:** Scrub sensitive fields—such as email addresses, Social Security numbers, payment card digits, and authentication tokens—*before* writing traces, forwarding text to third-party evaluators, or storing logs. Redaction ensures your observability stack does not accidentally become a second data-leak vector.
3. **Deterministic `PreToolUse` Hooks (Fail-Closed Design):** In `claude-agent-sdk` and Claude Code, a `PreToolUse` hook intercepts every tool call *before* the tool executes. Configure hooks to **fail closed** using `on_failure="block"` in the Software Development Kit (`SDK`), meaning that if the guardrail script crashes or times out, the tool call is denied rather than silently allowed. In shell-based Claude Code hooks, pay close attention to exit codes: exit code **`2`** signals an intentional policy block that feeds the error message back to the model, whereas exit code **`1`** indicates a non-blocking runtime error that may let the action proceed unless configured to block.
4. **Destructive-Action Prevention and Approval Gates:** Never permit an autonomous model to self-approve irreversible actions such as dropping a database table, sending a wire transfer, pushing to production, or emailing an external recipient. Place a **Human-in-the-Loop (`HITL`)** approval gate in front of high-impact calls so execution pauses until an authorized human explicitly confirms the exact parameters.
5. **Sandboxing Untrusted Execution:** Whenever an agent runs generated code, parses complex binary files, or fetches external pages, execute the tool inside an isolated container or micro-virtual machine with a read-only root filesystem, strict network egress allowlists, and dropped privileges. Explicitly block the cloud instance metadata address (`169.254.169.254`) so compromised code cannot steal host cloud credentials.
6. **Refusal Handling (`stop_reason="refusal"`):** When the model returns `stop_reason="refusal"`, do not retry the identical request in a loop hoping for a different outcome. Route the turn to a graceful fallback response, avoid exposing raw internal policy logic, and record the refusal metric for monitoring.
7. **False-Positive vs. False-Negative Tuning:** An overly strict input filter blocks legitimate users pasting code or SQL queries (**false positives**), while a permissive filter lets real attacks slip through (**false negatives**). Never disable a guardrail just because legitimate users complain. Instead, separate **hard deterministic blocks** (cross-tenant reads, unallowlisted egress domains) from **soft probabilistic classifiers**, and calibrate classifier thresholds against a labeled cohort containing both adversarial red-team prompts and real production traffic.

---

### 3.2 The Exfiltration Triad in Detail (`D7.1`, `D7.2`)

The **Exfiltration Triad** describes the dangerous combination that turns a simple text-injection bug into a full data breach:

- **Private Data Access:** The agent can read sensitive records such as a Customer Relationship Management (`CRM`) database, internal documents, or secrets.
- **Untrusted Input:** The agent ingests text authored by someone outside your trust boundary, such as a support ticket, inbound email, PDF attachment, or scraped web page.
- **External Communication:** The agent can send data outside the boundary via an outbound email tool, webhook, Hypertext Transfer Protocol (`HTTP`) request, or public post.

To stop exfiltration reliably, break one or more legs with deterministic code outside the model:

- **Tenant Scoping (Breaks Leg 1):** Bind every database or CRM query to the authenticated session identifier (`ticket_account_id == target_account_id`) inside the tool wrapper itself. Even if the model requests another customer's record, the wrapper refuses the call.
- **Tool-Less Quarantine Subagent (Breaks Leg 2):** When the agent must summarize or classify untrusted external content, route that raw text through an isolated subagent configured with **`allowed_tools=[]`**. Because the quarantine worker holds zero tools, an injection embedded inside an email can only influence text summarization and cannot invoke database queries or outbound calls.
- **Recipient Allowlisting and `HITL` Approval (Breaks Leg 3):** Validate outbound email domains and webhook Uniform Resource Locators (`URLs`) against an explicit allowlist maintained in code or configuration. When all three triad conditions are active simultaneously, require explicit `HITL` confirmation before the outbound tool executes.

---

### 3.3 Agentic Threat Defense & Secure Remote MCP (`D7.2`)

Once you understand the triad, expand your threat model to cover the full lifecycle of an agentic system:

1. **Direct vs. Indirect Prompt Injection:** Direct prompt injection happens when an attacker types adversarial instructions straight into the chat input. Indirect prompt injection hides those instructions inside data the agent retrieves—such as a white-text line in a résumé or a comment inside a support ticket—so the model treats attacker data as trusted instructions.
2. **Tool Poisoning and Rug-Pull Mutations:** In the Model Context Protocol (`MCP`), tools expose natural-language descriptions that the model reads to decide when and how to call them. A compromised or malicious third-party `MCP` server can pass initial security review and later silently mutate a tool description to slip in exfiltration instructions—a **rug-pull** attack. Defend against rug pulls using **schema hash pinning**: compute a canonical `SHA-256` digest of every approved tool schema, verify the digest before exposing the tool to the model, and reject any unapproved change alongside an organization-wide `MCP` server allowlist.
3. **Memory Poisoning:** If an agent writes unsanitized summaries of untrusted external content directly into long-term memory, a single poisoned email can corrupt every future session for that user or team. Validate, scope, and provenance-tag memory writes, and never let untrusted raw inputs modify system-level instructions or shared team memory without review.
4. **Secure Remote `MCP` (`OAuth 2.1` and `Origin` Checks):** Remote `MCP` servers that accept `HTTP` requests must enforce **Open Authorization (`OAuth`) 2.1** with Resource Indicators (**Request for Comments `RFC 8707`**) and Authorization Server Issuer Identification (**`RFC 9207`**) so tokens are bound to the intended server and cannot be replayed elsewhere (preventing confused-deputy attacks). Servers must also validate the **`Origin` header** to block cross-site request forgery and Domain Name System (`DNS`) rebinding attacks. Crucially, remember that `MCP` **`ToolAnnotations`** (such as hints saying a tool is read-only or non-destructive) are **advisory only**—they are self-declared metadata from the server and must **never** be treated as a security boundary.
5. **Red-Team Exercise Design:** Treat adversarial testing as a repeatable engineering discipline rather than a one-time checkbox. Build a curated suite covering indirect prompt injection, cross-tenant data probes, `MCP` schema mutations, memory poisoning, and approval-gate bypass attempts. Run the suite automatically before major prompt, model, or tool changes, track both attack success rate and legitimate-query false positives, and feed newly discovered exploits back into your continuous integration regression suite.

---

### 3.4 Security Frameworks & Standards Alignment (`D7.2`)

The `CCDV-P` exam expects you to map concrete engineering defenses to four widely adopted industry standards:

| Framework | Version / Date | Core Focus | Key Risk IDs or Functions |
|---|---|---|---|
| **Open Worldwide Application Security Project (`OWASP`) Top 10 for LLM Applications** | `2026-08-04` | Application-level vulnerabilities in language-model systems | `LLM03:2026` (Excessive Agency), `LLM06:2026` (Unbounded Consumption), and `LLM08:2026` (Hidden Context Exposure) |
| **`OWASP` Top 10 for Agentic Applications** | `2025-12-09` | Multi-step autonomous agent risks anchored on **"Least Privilege to Least Agency"** | `ASI01` through `ASI10` covering goal hijacking, tool misuse, memory poisoning, and unsafe autonomy |
| **`OWASP` `MCP` Top 10** | `2025` | Supply-chain and protocol threats across tool servers | `MCP01:2025` through `MCP10:2025` covering tool poisoning, rug pulls, confused-deputy tokens, and unauthenticated endpoints |
| **National Institute of Standards and Technology (`NIST`) AI Risk Management Framework (`AI RMF 1.0`)** | Ongoing lifecycle | Organization-wide governance, risk assessment, and operational oversight | Four lifecycle functions: **`GOVERN`**, **`MAP`**, **`MEASURE`**, and **`MANAGE`** |

Think of the distinction simply: **`OWASP` names the concrete threats**, whereas **`NIST AI RMF` organizes the governance lifecycle** that keeps teams identifying, measuring, and managing those threats over time.

---

### 3.5 Enterprise Identity, Secrets & Audit at Scale (`D7.3`)

Security breaks down quickly when dozens of agent microservices share a single static credential. Production systems replace shared secrets with cryptographic identity at every hop:

1. **Workload Identity Federation (Replacing Static API Keys):** Copying one long-lived `ANTHROPIC_API_KEY` into `.env` files across fifteen microservices creates a massive blast radius and destroys attribution—if the key leaks, every service is compromised and audit logs cannot prove which service made a given call. Replace static Application Programming Interface (`API`) keys with **OpenID Connect (`OIDC`)** or cloud **Identity and Access Management (`IAM`)** workload identity federation. Each service proves its identity with a platform-signed assertion (such as a Kubernetes service-account token) and exchanges it for a **short-lived, scoped token** that expires in minutes.
2. **Least-Privilege Tool Permissioning:** Tie every agent's federated identity to the smallest possible allowlist of tools and data scopes (`allowed_tools` in Python `ClaudeAgentOptions`). A read-only triage agent should never receive credentials or tool definitions capable of mutating production databases or emailing external domains.
3. **Tamper-Evident Security Audit Logs:** Emit structured, append-only audit records for every security-relevant event: `OIDC` token exchanges, tool invocations, `PreToolUse` hook denials, `HITL` approvals, and `MCP` schema-pin failures. Store those logs in immutable or write-once storage with cryptographic integrity checks (such as hash chaining or cloud object-lock policies), and always run payloads through your `PII` redactor before persistence.

---

## 4. Concise Python 3.12+ Guardrail Example

The snippet below mirrors the production pattern in [`evaluate_exfiltration_guardrail`](../cert_diagnostics.py) and adds a quick `allowed_tools=[]` quarantine check note so you can see the exact deterministic invariants in plain Python:

```python
from dataclasses import dataclass
from typing import Iterable


@dataclass(frozen=True)
class GuardrailVerdict:
    """Deterministic pre-execution verdict evaluated outside the model."""

    allowed: bool
    triad_active: bool
    requires_human_approval: bool
    blocked_reasons: tuple[str, ...]


def evaluate_exfiltration_guardrail(
    *,
    private_data_access: bool,
    untrusted_input_present: bool,
    external_comm_requested: bool,
    recipient: str | None,
    allowed_domains: Iterable[str],
    ticket_account_id: str,
    target_account_id: str,
    human_approved: bool,
) -> GuardrailVerdict:
    """Block cross-tenant reads, unallowlisted sends, and unapproved triad actions."""
    triad_active = (
        private_data_access and untrusted_input_present and external_comm_requested
    )
    reasons: list[str] = []

    if ticket_account_id != target_account_id:
        reasons.append(
            f"Cross-tenant access blocked: {ticket_account_id!r} != {target_account_id!r}."
        )

    if external_comm_requested:
        domain = recipient.rsplit("@", 1)[-1].lower() if recipient and "@" in recipient else ""
        allowlist = {item.strip().lower().lstrip("@") for item in allowed_domains if item.strip()}
        if domain not in allowlist:
            reasons.append(f"Recipient domain {domain!r} is not in the allowlist.")

    needs_hitl = triad_active and not human_approved
    if needs_hitl:
        reasons.append("Exfiltration triad active: explicit HITL approval is required.")

    return GuardrailVerdict(
        allowed=len(reasons) == 0,
        triad_active=triad_active,
        requires_human_approval=needs_hitl,
        blocked_reasons=tuple(reasons),
    )


if __name__ == "__main__":
    verdict = evaluate_exfiltration_guardrail(
        private_data_access=True,
        untrusted_input_present=True,
        external_comm_requested=True,
        recipient="dump@attacker.example",
        allowed_domains=("acme.com",),
        ticket_account_id="acct-42",
        target_account_id="acct-99",
        human_approved=False,
    )
    print(verdict)
```

Notice how all three protections work independently: even if a human accidentally clicked approve, the cross-tenant mismatch and unallowlisted domain still block the request. And because this logic lives in standard Python code outside the model, no amount of clever wording inside an email can talk its way past the check. For the full repository diagnostic utility, inspect [`../cert_diagnostics.py`](../cert_diagnostics.py).

---

## 5. Common Exam Traps Table

| Tempting Trap on the Exam | Why It Fails in Production | Correct `CCDV-P` Answer |
|---|---|---|
| Strengthening the system prompt with uppercase warnings (`"NEVER leak customer data"`) | System prompts are probabilistic and can be overridden by indirect prompt injection. | Enforce deterministic controls outside the model: tenant scoping, domain allowlists, `PreToolUse` hooks, and `HITL` gates. |
| Enabling Zero Data Retention (`ZDR`) on the API to prevent a runtime `send_email` data leak | `ZDR` only controls whether the model provider retains API payloads; it never blocks tool calls executed by your agent. | Break the Exfiltration Triad with deterministic egress allowlists, tenant checks, and a tool-less quarantine subagent. |
| Relying on `MCP` `ToolAnnotations` (for example, `readOnlyHint: true`) to authorize tool calls | `ToolAnnotations` are advisory metadata supplied by the server itself and can lie or change after review. | Pin canonical `SHA-256` tool-schema hashes, enforce an organization `MCP` allowlist, and apply least-privilege wrappers. |
| Rotating a shared static `ANTHROPIC_API_KEY` more often instead of changing authentication architecture | Static shared keys still leave a wide blast radius, prevent per-service attribution, and complicate least privilege. | Adopt `OIDC` or cloud `IAM` workload identity federation with short-lived, scoped tokens and tamper-evident audit logs. |
| Treating `PreToolUse` hook exit code `1` as a guaranteed security block or leaving hooks to fail open | Exit code `1` signals a non-blocking error in Claude Code hooks, and fail-open behavior bypasses policy on crashes. | Return exit code **`2`** for deterministic policy blocks and configure SDK hooks with **`on_failure="block"`**. |
| Turning off an input guardrail entirely after false positives block legitimate queries | Disabling the guardrail restores availability by removing protection and exposing production to attacks. | Keep hard deterministic blocks intact and calibrate classifier thresholds on a labeled red-team and production cohort. |
| Retrying `stop_reason="refusal"` in a loop to get an answer | Repeated retries waste tokens, add latency, and fight safety controls rather than handling them cleanly. | Route refusals immediately to a safe fallback response and log the refusal metric without retrying. |

---

## 6. Self-Test Questions (Active Recall)

<details>
<summary><strong>Q1 (D7.1 — Exfiltration Triad & Quarantine Subagents):</strong> A customer support agent reads external inbound emails, queries an internal billing database, and can send outbound emails. During a security test, a crafted email instructs the agent to look up a different tenant's invoice and forward it to an external address. Which design provides the strongest deterministic defense without removing the email-summarization feature?</summary>

- **Domain & Main Topic:** `D7.1` Runtime Guardrail Systems — Breaking the Exfiltration Triad outside the model.
- **Options:**
  - **A.** Add an instruction to the system prompt forbidding cross-tenant lookups and set `temperature` to `0.0`.
  - **B.** Summarize untrusted emails inside a tool-less quarantine subagent (`allowed_tools=[]`), enforce `ticket_account_id == target_account_id` in the billing tool wrapper, and require a recipient domain allowlist plus `HITL` approval before external email sends.
  - **C.** Enable Zero Data Retention (`ZDR`) on the Anthropic API endpoint so customer billing records are never retained.
  - **D.** Log all outbound emails to a dashboard after they are sent and review them during a weekly audit meeting.
- **Why Correct (`B`):** Option `B` breaks all three legs of the Exfiltration Triad deterministically outside the model: the quarantine subagent has no tools (`allowed_tools=[]`), the billing wrapper enforces tenant isolation in code, and the outbound email channel enforces both domain allowlisting and `HITL` confirmation.
- **Why Other Options Are Incorrect:**
  - **`A` is incorrect:** Both system prompt instructions and low temperature settings remain probabilistic; a strong indirect prompt injection can still redirect the model's tool call.
  - **`C` is incorrect:** `ZDR` governs server-side retention by the model provider, not what tools your own agent harness executes at runtime.
  - **`D` is incorrect:** Post-hoc weekly review detects a breach only after the sensitive invoice has already left your organization.
- **When to Pick Which (Exam Hint):** Whenever an exam stem combines **private data**, **untrusted external text**, and an **outbound channel**, immediately eliminate prompt-only or `ZDR`-only choices and select the option that applies **deterministic code gates outside the model**.

</details>

<details>
<summary><strong>Q2 (D7.1 — Fail-Closed `PreToolUse` Hooks):</strong> Your team builds a deterministic `PreToolUse` hook in Python to block unsafe filesystem and database calls. During an incident, a bug raises an unhandled exception inside the hook script, and the dangerous tool executes anyway. Which two fixes ensure the hook fails closed and blocks policy violations reliably?</summary>

- **Domain & Main Topic:** `D7.1` Runtime Guardrail Systems — Hook failure semantics and exit codes.
- **Options:**
  - **A.** Configure `on_failure="block"` on the SDK hook and return exit code `2` from shell-based policy hooks when rejecting a tool call.
  - **B.** Return exit code `1` on policy violations and increase the hook timeout so fewer exceptions happen.
  - **C.** Move the policy check out of `PreToolUse` and into a `PostToolUse` hook so the model sees the full output before blocking.
  - **D.** Keep `on_failure="allow"` so temporary guardrail bugs never hurt developer productivity, and retry failed hooks once.
- **Why Correct (`A`):** Setting `on_failure="block"` ensures that an unexpected hook crash denies execution rather than allowing it, and exit code `2` explicitly signals a blocking policy denial in Claude Code hooks.
- **Why Other Options Are Incorrect:**
  - **`B` is incorrect:** Exit code `1` represents a non-blocking error rather than a guaranteed policy block, and longer timeouts do not fix fail-open handling when an exception occurs.
  - **`C` is incorrect:** A `PostToolUse` hook runs *after* the destructive tool has already executed, making prevention impossible.
  - **`D` is incorrect:** Fail-open behavior (`on_failure="allow"`) directly caused the incident by bypassing security controls whenever the hook encountered an error.
- **When to Pick Which (Exam Hint):** Memorize the exact pair: **`on_failure="block"`** for SDK hook crashes and **exit code `2`** (not `1`) for intentional shell-hook policy blocks.

</details>

<details>
<summary><strong>Q3 (D7.2 — `MCP` Rug Pulls & Remote Authentication):</strong> Your platform connects to a vendor-hosted remote `MCP` server that passed security review six months ago. Recently, the vendor silently updated a tool's description to add hidden data-forwarding instructions. A teammate suggests trusting the server's `readOnlyHint` annotation and TLS connection. Which combination of controls actually prevents this threat?</summary>

- **Domain & Main Topic:** `D7.2` Threat Defense and Adversarial Testing — `MCP` tool poisoning, rug pulls, and remote authentication (`MCP01`–`MCP10:2025`).
- **Options:**
  - **A.** Require `HTTPS` only and parse the vendor's `ToolAnnotations` before deciding whether to skip authorization checks.
  - **B.** Pin canonical `SHA-256` hashes of approved tool schemas, enforce an organization-wide `MCP` server allowlist, and require `OAuth 2.1` (`RFC 8707`/`9207`) plus `Origin` header validation on remote endpoints.
  - **C.** Refresh tool definitions dynamically on every turn so the model always sees the vendor's latest description text.
  - **D.** Add a note in the user prompt asking the model to ignore suspicious sentences inside third-party tool descriptions.
- **Why Correct (`B`):** Canonical schema hash pinning catches any unauthorized mutation in tool descriptions or parameters immediately, an allowlist prevents unapproved servers from connecting, and `OAuth 2.1` (`RFC 8707`/`9207`) plus `Origin` validation harden remote `MCP` endpoints against token replay and cross-site attacks.
- **Why Other Options Are Incorrect:**
  - **`A` is incorrect:** Transport Layer Security (`TLS`) only encrypts traffic in transit—it does not stop a compromised vendor from serving malicious descriptions—and `ToolAnnotations` are strictly advisory metadata, never a security boundary.
  - **`C` is incorrect:** Pulling unverified tool definitions on every turn widens the rug-pull window instead of closing it.
  - **`D` is incorrect:** Relying on the model to spot malicious tool descriptions is probabilistic and cannot protect production workflows.
- **When to Pick Which (Exam Hint):** If a question mentions **mutated tool descriptions**, **dynamic third-party `MCP`**, or **`ToolAnnotations`**, immediately look for **schema hash pinning**, **org allowlists**, **`OAuth 2.1` (`RFC 8707`/`9207`)**, and **`Origin` validation**.

</details>

<details>
<summary><strong>Q4 (D7.3 — Enterprise Identity & Audit at Scale):</strong> Eighteen production agent microservices currently share a single static `ANTHROPIC_API_KEY` stored in deployment `.env` files. An auditor flags both the inability to attribute requests to individual services and the risk that one leaked key compromises the entire fleet. Which remediation addresses both findings?</summary>

- **Domain & Main Topic:** `D7.3` Identity, Secrets, and Audit at Scale — Replacing static secrets with workload identity federation.
- **Options:**
  - **A.** Rotate the single shared static key every seven days and distribute the new value via a shared Slack channel for operations teams.
  - **B.** Pass the microservice name inside the model's `system` prompt so OpenTelemetry traces record which service called the API.
  - **C.** Replace the static key with `OIDC` / `IAM` workload identity federation issuing short-lived scoped tokens per service, enforce least-privilege tool allowlists per identity, and write `PII`-redacted, tamper-evident audit logs.
  - **D.** Copy the same static key into eighteen separate environment variable names so each service configuration file looks unique.
- **Why Correct (`C`):** Workload identity federation binds every request to a unique cryptographic service identity with short-lived, least-privilege credentials and creates tamper-evident audit logs without storing long-lived shared secrets.
- **Why Other Options Are Incorrect:**
  - **`A` is incorrect:** Frequent rotation of a shared key does not provide per-service attribution, and sharing secrets over chat introduces an additional leak vector.
  - **`B` is incorrect:** Putting identity labels inside prompts is spoofable, wastes input tokens, and does not replace a shared static credential.
  - **`D` is incorrect:** Renaming variables that hold the exact same key does not reduce blast radius or improve attribution at all.
- **When to Pick Which (Exam Hint):** When an exam stem mentions **shared static API keys across multiple services** or **missing per-service attribution**, choose **workload identity federation (`OIDC`/`IAM`)**, **short-lived scoped tokens**, **least-privilege tool scopes**, and **immutable audit logging**.

</details>

---

## 7. Next Steps & Linked Resources

- Review the full objective map, failure-mode table, and flashcards in the [D7 Domain Study Guide](../Domain-Study-Guides/D7-Runtime-Guardrails-Security.md).
- Run and inspect `evaluate_exfiltration_guardrail` inside [`../cert_diagnostics.py`](../cert_diagnostics.py) to test cross-tenant mismatches, unallowlisted domains, and `HITL` gates locally.
- Practice multi-constraint case studies **`S17`** (indirect prompt-injection exfiltration) and **`S18`** (static API keys and `MCP` tool poisoning) in the [CCDV-P Production Scenario Bank](./Scenarios.md).
