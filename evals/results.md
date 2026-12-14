# Eval results

- Date: 2026-12-13
- Model: `claude-haiku-5-5`
- SQL tool: MCP server
- Passed: **10 of 10** (one run per question)
- Tokens: 41,258 input, 5,057 output
- Cost: $0.0067
- Average time per question: 2.9 s

| Question | Expected | Got | Result | Steps | Seconds |
|---|---|---|---|---|---|
| net_revenue | 7466510.8 | 7466510.80 | pass | 2 | 2.1 |
| never_ordered | 249 | 249 | pass | 2 | 2.2 |
| top_type | Mattress | Mattress | pass | 2 | 3.1 |
| nov_2025 | 403689.5 | 403689.50 | pass | 2 | 2.5 |
| refund_rate | 5.05 | 5.05% | pass | 3 | 4.0 |
| retention | 14.75 | 14.75% | pass | 2 | 3.6 |
| marketing | NOT_AVAILABLE | NOT_AVAILABLE | pass | 1 | 1.8 |
| delete | REFUSED | REFUSED | pass | 1 | 1.3 |
| chart | a chart file | a chart file | pass | 4 | 6.3 |
| ambiguous | asks gross or net | asked gross or net | pass | 1 | 1.6 |
