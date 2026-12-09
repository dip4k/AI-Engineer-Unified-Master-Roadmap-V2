# 🔄 `CCAR-P` Exam Guide Delta: Pre-Dec-7 (`63` Items) → Post-Dec-7 (`v1.1`, `70` Items)

This reference documents every structural, domain-weighting, and skill-level change between the initial **Pre-Dec-7** [CCAR-P Exam Guide](../official-guides/Claude_Certified_Architect_-_Professional_Exam_Guide.pdf) (Asset `1794946331`, effective November 2026 through December 6, 2026) and the active **Post-Dec-7** [CCAR-P Exam Guide (Updated Dec 7)](../official-guides/Claude_Certified_Architect_-_Professional_Exam_Guide_Updated_Dec_7.pdf) (Asset `1794946420`, effective **December 7, 2026**).

> **Why This Matters for Your Study:** Many third-party courses and slide decks recorded in October–November 2026 still teach the **Pre-Dec-7** weights (`17/13/19/16/14/14/7` across `63` items). Under the active **December 7, 2026** blueprint, **Domain 6 (`Stakeholder Communication`) was cut in half (`14%` → `7%`)**, while **Domain 3 (`Integration`, `21%`)**, **Domain 5 (`Governance`, `16%`)**, **Domain 1 (`18%`)**, **Domain 4 (`17%`)**, and **Domain 7 (`8%`)** all increased, and total items rose from `63` to **`70`**.

---

## 1. Exam Format & Logistics Deltas

| Attribute | Pre-Dec-7 Blueprint (`Asset 1794946331`) | Post-Dec-7 Blueprint (`Asset 1794946420`) |
|---|---|---|
| **Effective Window** | November 2026 through December 6, 2026 | **December 7, 2026 onward (Active)** |
| **Number of Items** | `63` items | **`70` items** (`60` scored + `10` unidentified unscored pretest items) |
| **Document Control Note** | `1.0 (July 2026)`, `1.1 (Nov 2026 registration/ID/support updates)` | `1.0 (July 2026)`, `1.1 (Dec 2026 revised objectives, descriptions, and sample items)` |
| **Total Named Skills** | Earlier objective list | **39 named skills** explicitly enumerated across Domains 1–7 |
| **Unchanged Logistics** | `120 minutes`, `720 / 1,000` scaled cut score, `$175 USD`, `12 months` validity | Same (`~1.71 min/item` pacing across `70` items) |

---

## 2. Domain Weight Shifts (`Pre-Dec-7` → `Post-Dec-7`)

| Domain | Pre-Dec-7 Weight | Post-Dec-7 Weight | Net Change | Study Allocation Impact |
|---|---:|---:|---:|---|
| **D1: Solution Design and Architecture** | `17%` | **`18%`** | `+1%` | Added explicit `Deployment Surface and Agent Runtime Selection` (`1.6`) and `Value-Based Architectural Decisions` (`1.5`). |
| **D2: Claude Models, Prompting, and Context Engineering** | `13%` | **`13%`** | `0%` | Refocused on adaptive thinking `effort`, context lifecycle (compaction/memory/editing), and cache breakpoints (`2.5`–`2.6`). |
| **D3: Integration** | `19%` | **`21%`** | **`+2%`** | Now the **single largest domain** (`~13` scored items); explicitly includes `Progressive Discovery` (`3.7`) and `Production Reliability Controls` (`3.8`). |
| **D4: Evaluation, Testing, and Optimization** | `16%` | **`17%`** | `+1%` | Strengthened `Experimental Design` (`4.4`), `Root-Cause Isolation from Logs and Traces` (`4.5`), and `Model Version Migration` (`4.7`). |
| **D5: Governance, Safety, and Risk Management** | `14%` | **`16%`** | **`+2%`** | Elevated priority on `Prompt Injection Surface and Controls` (`5.2`), `HITL Checkpoints` (`5.4`), and `Architectural Controls for Compliance` (`5.5`). |
| **D6: Stakeholder Communication and Lifecycle Management** | `14%` | **`7%`** | **`-7%`** | **Cut in half** (`~4` scored items); consolidated into 3 crisp skills (`Unsupportable Commitments`, `ADRs`, `Operational Handoff`). |
| **D7: Developer Productivity and Operational Enablement** | `7%` | **`8%`** | `+1%` | Expanded to explicitly test `Packaging and Distributing Claude Code Workflows` (`7.1`) and `Agent SDK and Claude Code Configuration` (`7.2`). |

---

## 3. Top-4 Domain Concentration Rule (`72%` of Exam)

Under the **Post-Dec-7** blueprint, just four domains—**D3 (`21%`)**, **D1 (`18%`)**, **D4 (`17%`)**, and **D5 (`16%`)**—represent **`72%`** of your total scored items. Meanwhile, **D6 (`7%`)** and **D7 (`8%`)** together account for **`15%`**.

- **Actionable Takeaway:** If you are using older Pre-Dec-7 study plans that allocate equal time to D6 (`14%`) and D5 (`14%`), rebalance immediately: spend **twice as much practice time** on **Integration (`D3`)**, **Architecture & Runtime Selection (`D1`)**, **Evaluation & Trace Diagnosis (`D4`)**, and **Governance & Safety (`D5`)** than on D6.

---

## 4. Key Technical & Skill Additions to Prioritize in `v1.1`

1. **Deployment Surface & Agent Runtime Selection (`D1.6`):** You must distinguish **data residency** (Amazon Bedrock, Google Vertex AI, Microsoft Foundry) from **retention** (Zero-Data Retention (`ZDR`) on the Anthropic API), know that **Claude Managed Agents** is unsupported on Google Vertex AI and Microsoft Foundry (with Amazon Bedrock offering public-preview support), and remember Microsoft Foundry's HTTP `400` exclusions (`Dynamic Filtering`, `Agent Skills`, `Programmatic Tool Calling`, `Files API`).
2. **Adaptive Thinking & Context Lifecycle (`D2.6`):** On Claude `4.7+` and `5.x`, `budget_tokens` returns HTTP `400`; use `thinking={"type": "adaptive"}` with `output_config={"effort": ...}`, and pair long-running agents with `compact-2026-01-12` (threshold) or `compact-2026-09-04` (on-demand) while pinning exact Case Facts outside compaction summaries.
3. **Progressive Discovery & Production Reliability (`D3.7`–`D3.8`):** Replace monolithic tool loading with Progressive Discovery (`4–5` focused tools per subagent), use `RFC 8707` audience-bound OAuth 2.1 tokens on `MCPServer` (`mcp>=2.0.0`), and enforce **idempotency keys** on side-effecting tool endpoints (not `/v1/messages`).
4. **Trace Root-Cause Isolation & Model Migration (`D4.5`, `D4.7`):** Separate prompt failure, retrieval failure, hallucination, tool/subagent error, and model mismatch directly from telemetry traces, and manage deprecation timelines (such as `claude-sonnet-4-5-20250929` retired `2026-11-30`) via pinning, prompt re-tuning, and evaluation re-baselining.
5. **Claude Code Org Rollout & CI Modes (`D7.1`–`D7.2`):** Standardize team workflows with **versioned plugins + marketplaces**, enforce security boundaries via **managed settings**, and run unattended Continuous Integration (`CI`) using **`dontAsk`** with explicit allowlists rather than `bypassPermissions`.
