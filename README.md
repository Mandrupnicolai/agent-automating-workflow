# Agent Automating Workflow

This is a small, local “agent” that performs **data cleanup** and **QA checks** on a CSV file, then outputs:

- A cleaned CSV
- A QA report (`.json` and `.md`)

It is intentionally lightweight and uses only Python standard library so it runs anywhere without extra dependencies.

## Quick start

1. Edit the config in `C:\Users\nicol\OneDrive\Dokumenter\Playground\agent-automating-workflow\config.json`
2. Run the agent:

```powershell
python C:\Users\nicol\OneDrive\Dokumenter\Playground\agent-automating-workflow\agent.py
```

Or use the helper script:

```powershell
PowerShell -File C:\Users\nicol\OneDrive\Dokumenter\Playground\agent-automating-workflow\run.ps1
```

## What the agent does

**Cleanup**
- Trims whitespace in string fields
- Attempts to coerce numeric/date types based on config
- Writes a cleaned CSV to the configured output path

**QA checks**
- Required columns present
- Required fields populated
- Duplicate rows by key columns
- Type validation errors
- Range violations for numeric fields
- Regex violations for string fields

## Inputs / Outputs (default)

- Input: `C:\Users\nicol\OneDrive\Dokumenter\Playground\agent-automating-workflow\sample_data\input.csv`
- Cleaned output: `C:\Users\nicol\OneDrive\Dokumenter\Playground\agent-automating-workflow\out\cleaned.csv`
- QA report (JSON): `C:\Users\nicol\OneDrive\Dokumenter\Playground\agent-automating-workflow\out\qa-report.json`
- QA report (Markdown): `C:\Users\nicol\OneDrive\Dokumenter\Playground\agent-automating-workflow\out\qa-report.md`

## Next steps

If you share your real data layout (columns, required fields, ranges), we can tune `config.json` to match it.
