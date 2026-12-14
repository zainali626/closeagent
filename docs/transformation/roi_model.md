# ROI Model - CloseAgent Pilot

A framework with explicit assumptions, not a promised return. Every
input is labeled: measured in this pilot, surveyed at design time, or
to be filled in with the adopting finance org.

## Cost side (measured)

- Model calls: every call is logged by the gateway with tokens,
  estimated cost, and latency (`data/gateway_log.jsonl`). A full
  12-question eval run on gpt-4.1-mini costs roughly $0.30 in API
  usage. Per-question cost is therefore measured, not estimated.
- Infrastructure: Databricks serverless warehouse (pilot: Free
  Edition), container hosting at scale-to-zero for the API.
- Build/operate: pilot built solo; production operate cost is the
  platform team's standard container + warehouse footprint.

## Benefit side (assumptions to validate)

Design-time research on close pain points (survey figures gathered
Nov 2026 when the pilot questions were scoped):

- Waiting on other departments was the top close blocker (56% of
  respondents) - addressed by missing-submission detection (Q2/Q4).
- Reconciliation was the top time sink; cash reconciliation alone was
  cited at 20-50 hours/month - addressed by exception itemization
  (Q1) and tie-out checks (Q6/Q7).
- Only 18% of teams closed within three business days.

Value model per close cycle:

    hours_saved = (flux commentaries drafted x minutes saved each)
                + (reconciliation checks automated x minutes saved)
                + (policy lookups answered with citation x minutes saved)
    value = hours_saved x loaded hourly rate of accounting staff
    net = value - (model cost + infrastructure + operate time)

Inputs the adopting org must supply before any ROI claim:
commentary count per close, current drafting time, loaded rate,
reconciliation hours. The pilot measures the first three during
Phase 1 (see rollout plan) rather than assuming them.

## What the pilot already proves

- Answer quality is gated and measured (eval score 3/12 to 11/12
  through diagnosed fixes), so benefit claims rest on verified
  answers, not demos.
- Run cost per question is known to the cent from gateway logs.
- Controls (permissions, citations, human approval) are demonstrated,
  which is what makes the time savings safe to take in a finance org.

## Honest limits

- No production hours-saved figure exists yet; anyone quoting one
  before Phase 1 measurement is guessing.
- Synthetic data proves mechanics and controls, not performance on
  a real chart of accounts with FX, allocations, and late adjustments.
