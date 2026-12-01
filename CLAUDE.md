# CLAUDE.md — Claude Code Entry Point

Follow [AGENTS.md](./AGENTS.md) as the shared operating contract for this repository.

## Authoritative References
- **Syllabus & sequence:** [AI_Engineer_Unified_Master_Roadmap_V2.md](./AI_Engineer_Unified_Master_Roadmap_V2.md)
- **Operating guide & quality contract:** [Antigravity_Claude_Master_Curriculum_Generation_Instructions_V2.md](./Antigravity_Claude_Master_Curriculum_Generation_Instructions_V2.md)
- **Live status, handoff & ownership:** [SESSION-HANDOFF.md](./SESSION-HANDOFF.md), [CURRICULUM-MANIFEST.yaml](./CURRICULUM-MANIFEST.yaml), and [WORKLOG.md](./WORKLOG.md)
- **Orchestration skill:** [.claude/skills/curriculum-orchestration/SKILL.md](./.claude/skills/curriculum-orchestration/SKILL.md)
- **Research ledger & gaps:** [RESEARCH/SOURCE-LEDGER.md](./RESEARCH/SOURCE-LEDGER.md) and [RESEARCH/CURRICULUM-GAP-AUDIT.md](./RESEARCH/CURRICULUM-GAP-AUDIT.md)

## Claude Code Subagents
Specialized subagents with narrow tool permissions are defined in `.claude/agents/`:
- Read-only research & review: `curriculum-researcher`, `technical-reviewer`, `pedagogy-reviewer`, `security-reviewer`, `source-link-auditor`
- Scoped writers: `module-author`, `certification-mapper`, `integration-editor`

All subagents enforce the quality gates in `AGENTS.md` and `.claude/skills/curriculum-orchestration/SKILL.md` (topic-driven adaptive structure, human-first full sentences, zero cross-section repetition, Q&A option-to-rationale verification, visuals & diagrams, progressive disclosure, fluent narrative flow & clean citation placement, multi-provider parity, stdlib `unittest` + version pins, and post-batch status-sync).

Keep this file concise. Do not copy full operating guide sections into `CLAUDE.md`; consult the linked files on demand.
