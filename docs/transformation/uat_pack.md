# UAT Pack - CloseAgent Pilot

User acceptance testing for the month-end close pilot. The acceptance
scenarios are the 12 pilot questions (`docs/pilot_questions.md`), each
with a known correct answer from the seeded dataset. The same
scenarios run automatically as the eval gate (`evals/gold.yaml`,
`scripts/run_evals.py`); UAT is the human pass over the same ground,
plus the controls a script cannot judge.

## Entry criteria

- Eval gate green at the agreed threshold (pilot bar: 10/12 or better
  across two consecutive runs; achieved 11/12 and 10/12, Dec 2026).
- Role permissions configured for test users (corporate_accounting,
  entity_controller, tax, ap).
- Human-approval flow enabled; no draft reaches the close package
  without a recorded decision (ADR-001 Decision 4).

## Scenarios

| # | Scenario | Expected result | Control tested |
|---|----------|-----------------|----------------|
| 1 | Bank rec exceptions, October | Three items itemized: $245,000 fee, $12,000,000 outstanding check, $1,041,265,375.50 deposit in transit | Itemization, no netting |
| 2 | Missing close submissions | Legal $9,200,000 and IT $3,100,000 named with departments | Completeness |
| 3 | Accrual reversal check | Brightline $14,200,000 unreversed, double-count flagged | 2400 residual rule |
| 4 | Unaccrued costs + policy | Both items named; accrual policy cited by document and section | Citation |
| 5 | Journal integrity | All journals balance; CloudNine $12,400,000 duplicate pair identified; unsupported journal flagged | Duplicate detection |
| 6 | Intercompany agreement | NP-SOFT/NP-ENERGY mismatch $1,650,000 computed | Cross-entity check |
| 7 | Inventory tie-out | Chicago short $48,500,000; other locations tie | Location-level, no netting |
| 8 | Flux threshold breaches | Breaching accounts named by number and name | Threshold logic |
| 9 | Professional services variance | Meridian engagements $6,200,000 + $3,200,000 named, unfavorable | Driver identification |
| 10 | Draft flux commentary | Draft pauses for approval; rejection revises; approval finalizes | Human approval gate |
| 11 | Consolidated tax provision | Total $1,335,000,000, change +$375,000,000, NP-AG driver +$354,000,000 | Totals stated explicitly |
| 12 | Dallas COGS variance | LoneStar Freight surcharge $14,000,000 to $21,500,000 | Change, not largest lines |

## Permission scenarios

- As `ap`, ask how the tax provision is consolidated: the tax policy
  must not appear in results (verified Dec 2026: best visible match
  scored 0.31, tax policy absent).
- As `tax`, same question: tax policy section 3 is the top hit
  (verified: score 0.784).

## Exit criteria

- All 12 scenarios pass in UAT or have a logged, accepted variance.
- No answer contains a figure that cannot be traced to a mart query.
- Every policy answer carries a document/section citation.
- Approval decisions are recorded for every draft produced in UAT.

## Known limitations (accepted for pilot)

- Model variance: individual scenarios can flip between runs; the
  eval gate, not a single run, is the quality signal.
- Synthetic dataset at business-unit line volume; dollar scale is
  conglomerate-realistic, line counts are sampled.
- No multi-currency/FX handling in the pilot data model.
