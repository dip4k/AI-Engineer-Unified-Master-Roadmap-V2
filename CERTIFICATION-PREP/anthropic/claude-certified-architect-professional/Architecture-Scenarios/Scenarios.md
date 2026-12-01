# CCAR-P Enterprise Architecture Scenarios (21 Scenarios Across Domains 1–7)

Each scenario mirrors the cognitive depth of the `CCAR-P` exam: competing business value pillars, binding compliance/SLA constraints, an explicit Architecture Decision Record (`ADR`), and a defensible model solution.

---

## Domain 1: Solution Design and Architecture (`S1`–`S3`)

### S1. Regulated Healthcare Claims Triage (Residency vs. Managed Runtime)
- **Constraints:** HIPAA Business Associate Agreement (`BAA`) + strict GCP US-central data-residency attestation; platform team wants Anthropic Managed Agents; product wants day-one feature releases.
- **Business Value Pillar:** Compliance & Risk Reduction + Operational Efficiency.
- **Model Solution & ADR:** Select **Google Vertex AI** + **self-hosted Claude Agent SDK**. Cloud residency is the binding constraint (eliminating Anthropic API and Managed Agents). Accept marketplace feature lag and own session state in Cloud Run/GKE.

### S2. Financial Advisory Memo Generator (Task Delegation & Value Pillars)
- **Constraints:** `p95` latency `< 15 s`, `$0.08` max cost per memo, zero unauthorized portfolio trades.
- **Model Solution & ADR:** Use an **Augmented-LLM Workflow** (deterministic intake -> `RAG` retrieval -> Claude Sonnet synthesis -> human advisor review). Delegate evidence gathering and drafting to Claude; retain final client recommendation and trade execution with the licensed human advisor.

### S3. Multi-Department Support Orchestrator (Decomposition & Failure Isolation)
- **Constraints:** Orchestrator routes to Billing, Shipping, and Account subagents; shipping API has frequent `503` outages.
- **Model Solution & ADR:** Enforce **typed Pydantic synthesis contracts** per subagent, isolate Shipping subagent behind a circuit breaker + timeout, and degrade gracefully (return Billing/Account status + explicit Shipping retry notice) rather than failing the entire orchestrator turn.

---

## Domain 2: Claude Models, Prompting, and Context Engineering (`S4`–`S6`)

### S4. High-Volume Ticket Router Exceeding Latency & Cost Ceilings
- **Constraints:** `50,000` tickets/day, `< 800 ms` `p95` SLA, currently running Opus with `effort="high"` on 2,500-token prompts.
- **Model Solution & ADR:** Downgrade routing to **Haiku** with **zero-shot structured output** (`output_config={"format": ...}`), escalate only ambiguous edge cases (`< 8%` of volume) to Sonnet, and place static taxonomy definitions at token 0 above a `2,048`-token cache breakpoint.

### S5. Cache-Busting System Prompt in Legal Contract Review
- **Constraints:** `4,500`-token static legal playbook + `120`-token user metadata; cache hit rate is `0%`.
- **Model Solution & ADR:** Move the dynamic `120`-token user ID/timestamp *after* the static playbook and tool schemas, and place `cache_control: ephemeral` immediately after the static block (satisfying the `1,024`/`4,096` token floor).

### S6. Long-Running Codebase Migration Agent Hitting Context Degradation
- **Constraints:** 45-turn sessions accumulate `180k` tokens of stale `grep`/test output, causing late-turn instruction drift.
- **Model Solution & ADR:** Enable **context editing** to prune stale tool outputs after summarization, pair with **threshold compaction (`compact-2026-01-12`)**, and externalize completed file checklists to a **memory tool**.

---

## Domain 3: Integration (`S7`–`S9`)

### S7. Expense Reimbursement Agent Double-Paying During 429 Surges
- **Constraints:** Client wrapper retries timeouts with exponential backoff; duplicate payments observed in finance ledger.
- **Model Solution & ADR:** Attach a deterministic **idempotency key** per reimbursement intent on the payments tool server so replayed retries return the original receipt without executing a second charge (see [`IdempotentToolExecutor`](../cert_diagnostics.py)).

### S8. Enterprise Policy Assistant Over 4 Million Documents
- **Constraints:** `p95` `< 2.0 s`, strict grounding required, documents update daily.
- **Model Solution & ADR:** Select a **Pre-Built Hybrid RAG Pipeline** with **Contextual Retrieval** (prepend chunk context at index time + BM25 + dense vector + reranker) and an explicit abstention fallback when rerank score `< threshold`. Reject full-corpus (exceeds window) and multi-turn agentic search (violates `2.0 s` SLA).

### S9. Multi-Client Internal Engineering Tools Platform
- **Constraints:** Tools must serve Claude Code, an internal Python web app, and an IDE plugin with per-user OAuth permissions.
- **Model Solution & ADR:** Expose tools via **MCP (`MCPServer` over Streamable HTTP)** with **OAuth 2.1 + RFC 8707 audience binding** and **Progressive Discovery** of tool schemas so agents only load schemas for active domains.

---

## Domain 4: Evaluation, Testing, and Optimization (`S10`–`S12`)

### S10. Customer-Facing Bot Passing Accuracy Evals but Hallucinating Refund Rules
- **Constraints:** Existing eval checks JSON schema and tone; production audits find fabricated refund exceptions.
- **Model Solution & ADR:** Add a **groundedness / faithfulness** metric (e.g., `ragas.metrics.collections` + claim-to-source verification) and a **negative-constraint refusal** test slice derived from real support transcripts.

### S11. Biased Pairwise LLM-as-Judge Favoring Verbose Candidate B
- **Constraints:** Judge picks Candidate B 78% of the time; human SMEs prefer concise Candidate A 65% of the time.
- **Model Solution & ADR:** Fix **position bias** (randomize A/B order across paired runs) and **verbosity bias** (update rubric to penalize unsupported padding and reward concise accuracy), then recalibrate Cohen's kappa against a 100-item human gold set.

### S12. Upcoming Model Deprecation (`claude-sonnet-4-5-20250929` Retired `2026-11-30`)
- **Constraints:** Candidate `claude-sonnet-4-6` passes 94% of functional evals but fails 6% on legacy XML formatting assertions.
- **Model Solution & ADR:** Migrate to `claude-sonnet-4-6`, replace brittle prompt-based XML parsing with **`output_config={"format": ...}` structured output**, re-baseline the eval suite, and complete cutover before the retirement date.

---

## Domain 5: Governance, Safety, and Risk Management (`S13`–`S15`)

### S13. Account-Change Agent Blocked by Over-Gating
- **Constraints:** 6-step workflow (read, lookup, plan, update contact, change billing plan with immediate charge, send confirmation email); gating every step creates 4-hour queues.
- **Model Solution & ADR:** Keep a **pre-execution HITL gate ONLY on `change_billing_plan`** (irreversible charge). Constrain confirmation email deterministically to the on-file address, let reversible contact updates run with audit logging, and leave read-only steps ungated.

### S14. Indirect Prompt Injection via Third-Party MCP Server & RAG Docs
- **Constraints:** Agent reads external vendor tickets via `MCP` and has access to an internal `send_webhook` tool.
- **Model Solution & ADR:** Delimit untrusted `MCP`/RAG content as data, remove `send_webhook` or restrict it to an allowlisted internal domain with parameter validation in code, and pin verified `MCP` server versions.

### S15. Multi-Tenant SaaS Legal Copilot Compliance Design
- **Constraints:** GDPR Art. 9 / strict tenant isolation, PII redaction in logs, EU processing residency.
- **Model Solution & ADR:** Deploy on **Vertex AI / Bedrock EU region**, run **pre-inference PII redaction** for telemetry, enforce **per-tenant vector namespaces + auth context** at query time, and write immutable structured audit logs.

---

## Domain 6: Stakeholder Communication and Lifecycle Management (`S16`–`S18`)

### S16. Discovery Notes Promising "Zero Hallucinations at 300 ms"
- **Constraints:** Sales discovery draft promises 100% factual accuracy and `< 300 ms` `p99` for a multi-tool Opus agent.
- **Model Solution & ADR:** Flag both as **unsupportable commitments**. Clarify SLA to `>= 98%` groundedness on golden set + deterministic tool validation + human escalation, and align latency target to tier/workflow reality.

### S17. Revising an Over-Optimistic ADR on Prompt-Only Security
- **Constraints:** Draft ADR claims "System prompt rules guarantee zero PII leakage" and omits cloud residency trade-offs.
- **Model Solution & ADR:** Revise ADR to state residual injection/leakage risk explicitly, add **deterministic PII redaction + code-level egress filters**, and document marketplace feature lag as an accepted trade-off.

### S18. Incomplete SRE Handoff Package Before Go-Live
- **Constraints:** Repo has app code and Dockerfile, but lacks model deprecation dates, `429` fallback runbooks, and eval release gates.
- **Model Solution & ADR:** Block cutover until handoff includes pinned model IDs + retirement calendar, `429`/circuit-breaker runbooks, OTel dashboard thresholds, and CI golden-eval regression gates.

---

## Domain 7: Developer Productivity and Operational Enablement (`S19`–`S21`)

### S19. Scaling a Team's Claude Code PR-Review Workflow Org-Wide
- **Constraints:** One team built great local Skills and hooks; security requires central control over allowed `MCP` servers and shell commands.
- **Model Solution & ADR:** Package Skills, commands, and subagents as a **versioned plugin** in the internal **marketplace**, while enforcing `MCP` allowlists, blocked commands, and audit hooks via **central managed settings**.

### S20. Configuring Headless Claude Code in CI Without `bypassPermissions`
- **Constraints:** CI job runs automated test-fix suggestions on PRs; platform team proposed `--permission-mode bypassPermissions`.
- **Model Solution & ADR:** Reject `bypassPermissions` on shared CI runners. Configure **`dontAsk`** mode with an explicit allowlist (read repo, run `unittest`, edit `src/`), plus pre-tool hooks blocking `.env`/secret access.

### S21. Preserving Human Ownership of AI-Generated Production Code
- **Constraints:** Velocity doubled after Claude Code rollout, but bugs slipped in when engineers rubber-stamped 1,000-line AI PRs.
- **Model Solution & ADR:** Enforce **`CODEOWNERS` + named human reviewer sign-off** (no bot self-merge), require passing CI test/SAST gates, and cap PR size or require structured change summaries so reviewers verify intent and edge cases.
