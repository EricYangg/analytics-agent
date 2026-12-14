# Store analytics agent

Ask questions about an online store in plain English. A Claude agent looks up the official metric
definition, writes SQL, runs it on a DuckDB copy of the data marts from my
[dbt warehouse](https://github.com/EricYangg/ecommerce-dbt) and answers from the result. It can
also draw charts and export CSV files. The data is synthetic.

## How it works

```
Google Sheet (definitions) --sync--> data/metrics.json
                                            |
                                        MCP server: run_sql, list_metrics, get_metric, export_csv
                                        ^                      ^
                          agent (--mcp), make_chart      Claude Desktop
```

1. The model gets the question, the table schema and a list of tools.
2. It asks for a tool. The code runs it and sends back the result.
3. This repeats until the model answers or reaches 8 steps.
4. Every model call and tool call is logged to `logs/` as JSON lines, with token counts.

| Tool | What it does |
|---|---|
| `run_sql` | Runs one read-only query |
| `list_metrics` | Lists official metrics and their definitions |
| `get_metric` | Returns one metric's definition and SQL |
| `export_csv` | Saves query rows to `exports/` |
| `make_chart` | Saves a bar or line chart (agent only) |

The agent can call these tools directly (the default) or get them from the MCP server (`--mcp`).
For one app, direct calls are simpler. The MCP server is for sharing the same data rules and
definitions with other apps.

## Metric definitions

Business users edit definitions in a Google Sheet. `scripts/sync_metrics.py` copies them into
`data/metrics.json` using a service account with view access to that one sheet. Every query is run
through the SQL guardrails first, and nothing is saved if any row fails.

## Guardrails

- One `SELECT` statement per call
- Read-only database connection, with file and network access turned off
- At most 100 rows returned to the model, and 5,000 in a CSV export
- 10 second query timeout
- Export file names are limited to letters, numbers, `_` and `-`
- Customer names and emails are not in the data

## Error handling

- Bad SQL, unknown metrics and tool failures go back to the model, so it can correct itself
- Empty results are flagged, so they are not read as zero
- API failures end with a readable message
- Ambiguous terms (revenue: gross or net?) get a clarifying question

## Results

Run on 2026-12-13 with `claude-haiku-5-5`, tools served over MCP, one run per question.

| Measure | Value |
|---|---|
| Questions passed | 11 of 11 |
| Tokens | 87,906 input, 6,289 output |
| Cost for the whole run | $0.012 |
| Average time per question | 3.4 s |

Per-question results are in [evals/results.md](evals/results.md). Expected values are verified
against the warehouse with SQL. The ambiguous question passes only if the agent asks "gross or net?"
without querying data. The 42 unit tests need no API key.

## Claude Desktop

The same MCP server works in Claude Desktop (tested on Windows). Open Settings, Developer,
Edit Config, add this with your own paths, then fully quit and reopen the app.

```json
{
  "mcpServers": {
    "store-analytics": {
      "command": "C:\\code\\analytics-agent\\.venv\\Scripts\\python.exe",
      "args": ["C:\\code\\analytics-agent\\src\\mcp_server.py"]
    }
  }
}
```

Below, Desktop uses the server for the number, then its own Gmail connector to save a draft.

![Claude Desktop using the MCP server](docs/claude_desktop_demo.png)

## Run it

Needs Python 3.12 and an Anthropic API key.

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python scripts/build_db.py
$env:ANTHROPIC_API_KEY = "your-key"
python -m src.agent "Which product type earns the most?"
```

Other commands:

```powershell
python -m pytest
python -m src.agent --mcp "What were gross sales in October 2026?"
python -m src.mcp_client
python -m evals.run_evals --mcp
```

Optional: to sync your own definitions, share a sheet (tab `metrics`, columns `name`,
`definition`, `sql`, `owner`) with a service account, set `METRICS_SHEET_ID` and
`GOOGLE_SHEETS_KEY`, then run `python scripts/sync_metrics.py`.
`scripts/export_marts.py` refreshes `data/marts/` from BigQuery.

## Current scope

- Runs locally for one user, with no hosting, sign-in or monitoring.
- Answers come from warehouse tables and metric definitions. Document retrieval (RAG) is not included.
- Each question stands alone, apart from replies to clarifying questions.
- Core metric SQL comes from the definitions. The model adds filters and grouping, and every query
  is logged for review.
- Edit access to the definitions sheet should be limited, since its SQL is what the agent runs.
- Claude Desktop shares the tools but not the agent's prompt, so clarification behaviour can differ.
- The evaluation is a smoke test of 11 questions, one run each. Chart and CSV contents are not scored.

## Roadmap

- A larger evaluation set with repeated runs
- Automated tests in CI
- Retrieval over the dbt model documentation
- A hosted server with sign-in and access control
