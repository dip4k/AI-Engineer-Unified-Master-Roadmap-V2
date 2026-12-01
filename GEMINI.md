# GEMINI.md — Antigravity / Gemini Entry Point

Follow [AGENTS.md](./AGENTS.md) as the shared operating contract for this repository.

## Quick Start for Antigravity / Gemini Agents
1. Read [SESSION-HANDOFF.md](./SESSION-HANDOFF.md), [WORKLOG.md](./WORKLOG.md), and [CURRICULUM-MANIFEST.yaml](./CURRICULUM-MANIFEST.yaml) first to determine the current stage, verified invariants, and locked scope.
2. Activate the workspace skill [.agents/skills/curriculum-orchestration/SKILL.md](./.agents/skills/curriculum-orchestration/SKILL.md) when planning, delegating, authoring, or validating curriculum stages.
3. Read [AI_Engineer_Unified_Master_Roadmap_V2.md](./AI_Engineer_Unified_Master_Roadmap_V2.md) for the exact syllabus and [Antigravity_Claude_Master_Curriculum_Generation_Instructions_V2.md](./Antigravity_Claude_Master_Curriculum_Generation_Instructions_V2.md) (plus [00-LEARNING-GUIDE/Lesson-Template.md](./00-LEARNING-GUIDE/Lesson-Template.md)) for the topic-driven 6 Core Building Blocks (with the 12-section layout as an optional default) and quality rubric.

## Delegation in Antigravity
- **Read-only research:** Invoke the built-in `research` subagent in parallel for independent domains. Note that its sandbox has no shell network access, so instruct it to use `search_web` and `read_file` and clearly report any PDF/URL it could not fetch directly so the orchestrator can verify.
- **Scoped writers & reviewers:** Use `define_subagent` (`EnableWriteTools: false` for reviewers; `EnableWriteTools: true` for bounded module authors) and `invoke_subagent` with explicit single-file ownership. Enforce all `AGENTS.md` quality gates (topic-driven adaptive structure, human-first full sentences, zero cross-section repetition, Q&A option-to-rationale verification, visuals & diagrams, progressive disclosure, fluent narrative flow & clean citation placement, multi-provider parity, stdlib `unittest`, version pins, and post-batch status-sync).
- **Large fan-outs:** Use `run_workflow` only when orchestrating many independent module checks or parallel validation passes.
