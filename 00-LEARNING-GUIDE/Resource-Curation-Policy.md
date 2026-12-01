# Resource Curation & Source Verification Policy

AI tooling, model capabilities, SDK signatures, and certification exam blueprints evolve rapidly. This policy keeps the repository **accurate, auditable, and free of link rot or unverified claims**. All curated references live in [RESEARCH/SOURCE-LEDGER.md](../RESEARCH/SOURCE-LEDGER.md) (`SRC-001`–`SRC-069`+) and [CERTIFICATION-PREP/BLUEPRINT-VERSION-LOG.md](../CERTIFICATION-PREP/BLUEPRINT-VERSION-LOG.md).

---

## 1. Source Authority Hierarchy (`T1` -> `T3`)

Every technical claim, SDK signature, regulatory threshold, or exam objective in this repository must rely on the highest-authority tier available:

| Tier | Allowed Sources | Permitted Authority |
|---|---|---|
| **Tier 1 (`T1` — Primary / Official)** | Official platform/vendor docs (`platform.claude.com`, `code.claude.com`, `privacy.anthropic.com`), official SDK repos/PyPI (`anthropic`, `claude-agent-sdk`, `mcp`), official exam guide PDFs (`CERTIFICATION-PREP/anthropic/official-guides/`), standards bodies (MCP spec, OWASP, NIST, OpenTelemetry, EUR-Lex, Illinois General Assembly), and canonical peer-reviewed/arXiv mechanism papers | Authoritative for API behavior, pricing/limits, SDK syntax, compliance rules, and exam blueprints |
| **Tier 2 (`T2` — Authoritative Secondary / Maintainer)** | Cloud provider architecture docs (AWS, Google Cloud, Microsoft Learn), framework maintainer guides (`docling`, `langgraph`, `temporalio`, `qdrant`, `pgvector`, `ragas`), and named engineering postmortems/benchmarks (`OmniDocBench`, Hamel Husain, Eugene Yan) | Authoritative for framework implementation details, cloud parity limits, and empirical engineering practices |
| **Tier 3 (`T3` — Corroboration / Gap Audit Only)** | Industry roadmaps (`roadmap.sh`, FSDL, LLM Zoomcamp) and open-source study curricula (`dip4k`) | Used strictly during Stage 1/2 gap audits to spot missing competencies; **never** cited as platform, SDK, or certification exam authority |

---

## 2. Mandatory Source Metadata Schema

Do not drop bare URLs into modules ("link dumps"). Every external source added to [RESEARCH/SOURCE-LEDGER.md](../RESEARCH/SOURCE-LEDGER.md) or a module's Section 11 (*Resources*) must record:

1. **Source ID:** Stable ledger identifier (`SRC-XXX`)
2. **Topic / Claim:** Exact technical behavior or exam fact supported
3. **Source Title & Owner:** Document title and publisher
4. **Canonical URL:** Exact verified URL (no URL shorteners or guessed paths)
5. **Tier:** `T1`, `T2`, or `T3`
6. **Date Checked:** `YYYY-MM-DD`
7. **Version / Lifecycle Status:** `GA`, `Active`, `Beta`, `Preview`, `Legacy`, `Deprecated`, `Retired`, or effective exam date
8. **Applicable Modules / Certs:** Which `M00`–`M14` or `CCDV-F` / `CCDV-P` / `CCAR-P` items use it
9. **Confidence & Corroboration:** High / Medium-High + second verifying doc or archived PDF hash
10. **Link Status:** `Verified via search_web`, `Verified & archived locally` (with SHA-256 prefix), or `Indexed via search_web; direct fetch unavailable`

---

## 3. Version-Sensitivity, Deprecations & Cloud Parity Rules

1. **Label Lifecycle States Explicitly:** Every model, endpoint, and beta header must state whether it is `GA`, `Beta`, `Preview`, `Legacy`, `Deprecated`, or `Retired` (for example, `claude-sonnet-4-5` retired `2026-11-30`; `compact-2026-09-04` and `memory_20250818` beta status).
2. **Never Assume Cloud Parity:** Features available on Anthropic's first-party API (`platform.claude.com`) often differ on Amazon Bedrock, Google Vertex AI, and Microsoft Foundry (for example, Microsoft Foundry returns `400` on dynamic filtering, Agent Skills, programmatic tool calling, and Files API; Claude Managed Agents is Anthropic-hosted only; Bedrock/Vertex impose smaller `32MB` PDF payload caps than first-party `128MB`). Always cite the cloud-specific documentation when claiming cloud support.
3. **Mark Unresolved Conflicts Honestly:** When primary docs and regional endpoint behavior conflict (such as `memory_20250818` or compaction support lag on specific Vertex AI regions), document the uncertainty explicitly rather than guessing.
4. **Quarterly Review Cadence:** Review version-sensitive modules (`M01`, `M03`, `M05`, `M08`, `M09`, `M12`, `M13`) quarterly or immediately upon major Anthropic/MCP/OWASP releases, logging updates in [CHANGELOG.md](../CHANGELOG.md) and [Progress-Tracker.md](./Progress-Tracker.md) §6.

---

## 4. Certification Blueprint Immutability Policy

1. **Archive Official PDFs Locally:** Official vendor exam guide PDFs live under `CERTIFICATION-PREP/<provider>/official-guides/` (see [anthropic/official-guides/README.md](../CERTIFICATION-PREP/anthropic/official-guides/README.md)) with SHA-256 digests recorded in [BLUEPRINT-VERSION-LOG.md](../CERTIFICATION-PREP/BLUEPRINT-VERSION-LOG.md).
2. **Never Silently Overwrite Legacy Blueprints:** When Anthropic updates an exam (such as the `2026-12-07` cutover shifting `CCDV-F` from `53` to `70` items and `CCAR-P` from `63` to `70` items), keep both the pre-cutover delta and the new primary blueprint documented so candidates testing before or after the cutover date never mix weights.
3. **Zero Leaked / Proprietary Exam Questions:** All practice questions, scenarios, and mock exams must be 100% original and aligned only to publicly published official exam guide objectives.

---

## 5. Truthfulness, Anti-Link-Dump & Offline Verification Rules

- **Zero Fabricated URLs or Metrics:** Never invent a URL, SDK parameter, PyPI version, latency number, or exam weight. If a source cannot be accessed or verified, omit the unverified claim or swap to an inspected `T1`/`T2` source and document the limitation.
- **Anti-Link-Dump Rule:** Add an external resource to a lesson's Section 11 **only** when it directly supports a concrete learning objective or engineering decision—never pad lists for volume.
- **Fact vs. Recommendation Separation:** Clearly distinguish verified platform/standard facts (with Source ID and date) from engineering recommendations and version-sensitive behavior.
- **Sandboxed / Restricted Network Handling:** When automated scripts run in a local or CI shell without outbound internet access, verify all internal Markdown relative paths deterministically on disk and log external URL verification dates in [RESEARCH/SOURCE-LEDGER.md](../RESEARCH/SOURCE-LEDGER.md).
