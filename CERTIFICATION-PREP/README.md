# Certification Preparation Hub

This directory organizes vendor certification study materials using a semantic, multi-provider layout so additional providers (e.g., `openai/`, `gemini/`, `github-copilot/`) can be added cleanly alongside `anthropic/`.

## Directory Convention

```text
CERTIFICATION-PREP/
├── README.md
├── BLUEPRINT-VERSION-LOG.md
└── <provider>/
    ├── official-guides/                     # Local archived copies of official vendor exam guide PDFs
    └── <certification-slug>/                # Semantic certification study folder
        ├── Exam-Blueprint.md
        ├── Coverage-Matrix.md
        ├── Error-Notebook.md
        ├── Domain-Study-Guides/
        ├── Scenario-Bank/
        ├── Artifact-Diagnostics/
        ├── Cheat-Sheets/
        ├── Refreshers/
        ├── Question-Bank/
        └── Mock-Exams/
```

## Current Providers & Certifications

### Anthropic (`anthropic/`)
All Anthropic certification prep materials use **Python** for code, SDK snippets, and artifact diagnostics, with **plain, easy-to-understand** explanations.

- **Official Guides Archive:** [anthropic/official-guides/](./anthropic/official-guides/README.md)
- **Claude Certified Developer – Foundations (`CCDV-F`):** [claude-certified-developer-foundations/](./anthropic/claude-certified-developer-foundations/)
- **Claude Certified Developer – Professional (`CCDV-P`):** [claude-certified-developer-professional/](./anthropic/claude-certified-developer-professional/)
- **Claude Certified Architect – Professional (`CCAR-P`):** [claude-certified-architect-professional/](./anthropic/claude-certified-architect-professional/)

> **Future Providers (Reserved Convention):** `openai/`, `gemini/`, `github-copilot/`.
