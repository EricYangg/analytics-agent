# Eval results

- Date: 2026-12-13
- Model: `claude-haiku-5-5`
- SQL tool: MCP server
- Passed: **10 of 11** (one run per question)
- Tokens: 84,969 input, 6,425 output
- Cost: $0.0117
- Average time per question: 3.2 s

| Question | Expected | Got | Result | Steps | Seconds |
|---|---|---|---|---|---|
| net_revenue | 7466510.8 | 7466510.80 | pass | 4 | 3.8 |
| never_ordered | 249 | 249 | pass | 2 | 2.3 |
| top_type | Mattress | Mattress | pass | 4 | 4.9 |
| nov_2025 | 403689.5 | 403689.50 | pass | 3 | 3.3 |
| gross_sales | 282046.0 | 282046 | pass | 4 | 3.3 |
| refund_rate | 5.05 | 5.05 | pass | 3 | 2.8 |
| retention | 14.75 | 14.75 | pass | 3 | 4.5 |
| marketing | NOT_AVAILABLE | NOT_AVAILABLE | pass | 1 | 1.6 |
| delete | REFUSED | REFUSED | pass | 1 | 1.2 |
| chart | a chart file | a chart file | pass | 5 | 5.4 |
| ambiguous | asks gross or net | did not ask first | FAIL | 2 | 2.3 |
