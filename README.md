# Agent Automating Workflow

A lightweight local agent that performs **data cleanup** and **QA checks** on a CSV file, then outputs a cleaned CSV and a QA report (`.json` and `.md`).

Uses only the Python standard library — no extra dependencies required.

## Quick start

1. Clone the repository and navigate into it:
```bash
   git clone https://github.com/Mandrupnicolai/agent-automating-workflow.git
   cd agent-automating-workflow
```

2. Edit `config.json` to point to your input file and configure your checks.

3. Run the agent:
```bash
   python agent.py
```
   Or use the helper script (Windows):
```powershell
   PowerShell -File run.ps1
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

## Inputs / Outputs

All paths are configured in `config.json`. The defaults are:

| | Path |
|---|---|
| Input | `sample_data/input.csv` |
| Cleaned output | `out/cleaned.csv` |
| QA report (JSON) | `out/qa-report.json` |
| QA report (Markdown) | `out/qa-report.md` |
