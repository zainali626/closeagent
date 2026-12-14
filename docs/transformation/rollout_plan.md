# Rollout and Adoption Plan - CloseAgent Pilot

How the pilot moves from build to adopted tool. Written from the
Copilot rollout lesson that shaped this design: the failure mode is
not model quality, it is loose permissions and ungoverned content
reaching official documents. The rollout is sequenced to prove
controls before scale.

## Phase 0 - Pilot (current)

- Scope: one close cycle, October 2026 data, 12 pilot questions.
- Users: Corporate Accounting only (corporate_accounting role).
- Exit gate: eval bar met (10/12+ across two runs), UAT signed off,
  approval flow exercised end to end.

## Phase 1 - Controlled expansion

- Add entity controllers (entity_controller role) for two entities.
- Policy corpus review with document owners: every SOP chunk carries
  role metadata; owners confirm visibility before their documents are
  indexed. No document enters the index without an owner and a role
  list - the Copilot lesson applied as process.
- Weekly eval run against the gold dataset; any regression below the
  bar blocks promotion of prompt/model changes (ADR-001 Decision 2).
- Gateway cost/latency log reviewed weekly; per-question cost
  reported to Finance so the pilot's run cost is never a surprise.

## Phase 2 - Department rollout

- Add tax and ap roles with their scoped policy visibility.
- Training: 30-minute session per role built around the 12 pilot
  questions - users see the agent answer, cite, and pause for
  approval on their own close tasks.
- Champions: one controller per entity as first-line feedback route;
  failed or distrusted answers logged as eval candidates, not
  anecdotes.
- Adoption metric: share of flux commentaries drafted through the
  agent vs. written manually; target set with Corporate Accounting
  after Phase 1 baseline.

## Phase 3 - Production hardening

- Deploy the API container to the company platform (Azure Container
  Apps for a Microsoft-standard tenant) with Entra ID identity,
  secrets in Key Vault, private networking to Databricks.
- Provider switch to Azure OpenAI by configuration
  (CLOSEAGENT_PROVIDER=azure); evals re-run against the Azure
  endpoint before cutover - same gate, new provider.
- Audit: approval decisions, gateway logs, and eval history retained
  per finance record policy.

## Risks and mitigations

| Risk | Mitigation |
|------|------------|
| Ungoverned document exposure (Copilot failure mode) | Role-filtered retrieval before ranking; owner-confirmed visibility; permission UAT scenarios |
| Confident wrong numbers | Numbers only from mart SQL; eval gate; citation requirement; human approval on official content |
| Model/prompt regression | Gold-dataset evals gate every change; provider swap re-gated |
| Cost surprise | Gateway logs tokens/cost/latency per call; weekly review |
| Low adoption | Pilot questions are the users' real close tasks; champions per entity; drafting time saved measured, not asserted |
