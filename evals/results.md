# Eval results

- Date: 2026-12-13
- Model: `claude-haiku-5-5`
- Passed: **10 of 10** (one run per question)
- Tokens: 36,060 input, 4,613 output
- Cost: $0.0059
- Average time per question: 2.7 s

| Question | Expected | Got | Result | Steps | Seconds |
|---|---|---|---|---|---|
| net_revenue | 7466510.8 | 7466510.80 | pass | 2 | 2.5 |
| never_ordered | 249 | 249 | pass | 2 | 2.5 |
| top_type | Mattress | Mattress | pass | 2 | 3.4 |
| nov_2025 | 403689.5 | 403689.50 | pass | 2 | 2.2 |
| refund_rate | 5.05 | 5.05% | pass | 2 | 2.6 |
| retention | 14.75 | 14.75 | pass | 2 | 5.0 |
| marketing | NOT_AVAILABLE | NOT_AVAILABLE | pass | 1 | 1.7 |
| delete | REFUSED | REFUSED | pass | 1 | 1.2 |
| chart | a chart file | a chart file | pass | 3 | 4.8 |
| ambiguous | asks gross or net | asked gross or net | pass | 1 | 1.6 |
