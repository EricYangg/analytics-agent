# Store analytics agent

Ask questions about an online store in plain English. A Claude agent writes SQL, runs it on a
DuckDB copy of the data marts from my [dbt warehouse](https://github.com/EricYangg/ecommerce-dbt),
answers from the results and can draw charts. The data is synthetic.

## How it works

1. The model receives the question, the table schema and two tools: `run_sql` and `make_chart`.
2. It asks for a tool. The code runs it and sends back the result.
3. This repeats until the model answers or reaches 8 steps.
4. Every model call and tool call is logged to `logs/` as JSON lines, with token counts.

The SQL tool is also served over MCP, with the schema as a resource.

## Guardrails

- One `SELECT` statement per call
- Read-only database connection, with file and network access turned off
- At most 100 rows returned
- 10 second query timeout
- Customer names and emails are not exported

## Error handling

- Bad SQL and tool failures go back to the model as messages, so it can correct itself
- Empty results are flagged, so they are not read as zero
- API failures end with a readable message
- Ambiguous terms (revenue: gross or net?) get a clarifying question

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
python -m src.mcp_client
python -m evals.run_evals
```

`scripts/export_marts.py` refreshes `data/marts/` from BigQuery.

### Claude Desktop

Open Settings, Developer, Edit Config, add this with your own paths, then restart Claude Desktop.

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

## Results

TODO: paste the summary from `evals/results.md`.

## Limits

- Ten test questions, one run each. This is a smoke test, not a reliable accuracy figure.
- The clarification rule in the prompt uses revenue as its example, so the ambiguous test is easy.
- The chart test checks that a file was made, not that the chart is right.
- The test prompt names the words to use for "cannot answer" and "refused", which makes those two easier.
- The SQL can run correctly and still answer the wrong question. Check the logged query.
- Metric definitions live in a short hand-written note in `src/schema.py`.
- No conversation memory beyond a reply to a clarifying question.
- No document retrieval (RAG). The agent only queries tables.
- Local only. No hosting, authentication or monitoring.

## Next steps

- Grow the test set and run each question several times.
- Add retrieval over the dbt model documentation so the agent can look up metric definitions.
- Add CI for the tests.
