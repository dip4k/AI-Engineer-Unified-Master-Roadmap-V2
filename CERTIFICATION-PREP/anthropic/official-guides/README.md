# Anthropic Official Exam Guides Archive

Local copies of official Anthropic certification exam guide PDFs are archived here so objective mapping, blueprint diffs, and audit traceability never depend on external CDN availability.

## Inventory & Local Archive Status

| Exam Code | Certification Title | Version / Effective Date | Local File | Size | SHA-256 (prefix) | Official Source URL | Local Status |
|---|---|---|---|---:|---|---|---|
| `CCDV-F` (Pre-Dec-7) | Claude Certified Developer – Foundations | v1.0 (Effective July 2026; through 6 Dec 2026; 53 items) | `Claude_Certified_Developer-Foundations_Exam_Guide_v1_0.pdf` | 387,955 B | `8C52679323CB` | https://everpath-course-content.s3-accelerate.amazonaws.com/instructor/6nizmqk8tpzpfjvt6qmmav7rh/public/1783542875/Claude+Certified+Developer+%E2%80%93+Foundations+Exam+Guide.pdf | `archived_local` |
| `CCDV-F` (Dec-7+) | Claude Certified Developer – Foundations | v1.1 (Effective 7 Dec 2026; 70 items) | `Claude_Certified_Developer_-_Foundations_Exam_Guide_Updated_Dec_7.pdf` | 166,887 B | `4E1DC064795D` | https://cc.sj-cdn.net/instructor/6nizmqk8tpzpfjvt6qmmav7rh/public/1794946771/Claude_Certified_Developer_-_Foundations_Exam_Guide_Updated_Dec_7.pdf | `archived_local` |
| `CCDV-P` | Claude Certified Developer – Professional | v1.0 (Effective Nov 2026; 70 items) | `Claude_Certified_Developer-Professional_Exam_Guide.pdf` | 167,422 B | `189ACCDCB26D` | https://cc.sj-cdn.net/instructor/6nizmqk8tpzpfjvt6qmmav7rh/public/1794947325/Claude_Certified_Developer-Professional_Exam_Guide.pdf | `archived_local` |
| `CCAR-P` (Pre-Dec-7) | Claude Certified Architect – Professional | v1.1 (Effective Nov 2026; through 6 Dec 2026; 63 items) | `Claude_Certified_Architect_-_Professional_Exam_Guide.pdf` | 159,023 B | `3DD2A14E3613` | https://cc.sj-cdn.net/instructor/6nizmqk8tpzpfjvt6qmmav7rh/public/1794946331/Claude_Certified_Architect_-_Professional_Exam_Guide.pdf | `archived_local` |
| `CCAR-P` (Dec-7+) | Claude Certified Architect – Professional | v1.1 (Effective 7 Dec 2026; 70 items) | `Claude_Certified_Architect_-_Professional_Exam_Guide_Updated_Dec_7.pdf` | 183,200 B | `D5E286BCC2E2` | https://cc.sj-cdn.net/instructor/6nizmqk8tpzpfjvt6qmmav7rh/public/1794946420/Claude_Certified_Architect_-_Professional_Exam_Guide_Updated_Dec_7.pdf | `archived_local` |

## Refreshing Local PDFs

```powershell
$guides = @{
  "Claude_Certified_Developer-Foundations_Exam_Guide_v1_0.pdf" = "https://everpath-course-content.s3-accelerate.amazonaws.com/instructor/6nizmqk8tpzpfjvt6qmmav7rh/public/1783542875/Claude+Certified+Developer+%E2%80%93+Foundations+Exam+Guide.pdf"
  "Claude_Certified_Developer_-_Foundations_Exam_Guide_Updated_Dec_7.pdf" = "https://cc.sj-cdn.net/instructor/6nizmqk8tpzpfjvt6qmmav7rh/public/1794946771/Claude_Certified_Developer_-_Foundations_Exam_Guide_Updated_Dec_7.pdf"
  "Claude_Certified_Developer-Professional_Exam_Guide.pdf" = "https://cc.sj-cdn.net/instructor/6nizmqk8tpzpfjvt6qmmav7rh/public/1794947325/Claude_Certified_Developer-Professional_Exam_Guide.pdf"
  "Claude_Certified_Architect_-_Professional_Exam_Guide.pdf" = "https://cc.sj-cdn.net/instructor/6nizmqk8tpzpfjvt6qmmav7rh/public/1794946331/Claude_Certified_Architect_-_Professional_Exam_Guide.pdf"
  "Claude_Certified_Architect_-_Professional_Exam_Guide_Updated_Dec_7.pdf" = "https://cc.sj-cdn.net/instructor/6nizmqk8tpzpfjvt6qmmav7rh/public/1794946420/Claude_Certified_Architect_-_Professional_Exam_Guide_Updated_Dec_7.pdf"
}
foreach ($name in $guides.Keys) {
  curl.exe -sSL --max-time 30 -o (Join-Path $PSScriptRoot $name) $guides[$name]
}
```

> **Governance Rule:** Never silently overwrite an older guide PDF when a new version ships. Keep dated/versioned copies so learners preparing under an earlier blueprint retain full traceability.
