# ADR-002: Models are cloud-only - Triton removed as a gateway provider

Status: accepted 2026-11-21 (Zain, after an architect-perspective review of
the design). Supersedes the provider half of ADR-001 Decision 3: the
gateway rule itself stands - all model calls still go through the gateway -
but the providers behind it change.

## Context

ADR-001 Decision 3 named two gateway providers: a hosted model API and the
self-hosted NVIDIA Triton endpoint from Zain's earlier personal project
(Phi-3 on AWS EKS). Reviewing the design as an architect at a conglomerate
would, that second provider does not survive scrutiny:

- Large multi-entity companies consume models through the clouds and data
  platforms they already hold contracts with. Self-hosted GPU inference is
  the exception, reserved for extreme data-residency or very-high-volume
  cases - neither applies to a month-end close agent.
- Self-hosting carries an operations burden a platform team must justify:
  GPU capacity and utilization, patching, scaling, and on-call for the
  inference tier. Zain knows this burden first-hand from operating the
  Triton project, which is precisely why the cloud choice is credible.
- The estate in this design already runs two clouds' platforms -
  Databricks and Microsoft Fabric / Azure. Both offer governed model
  access inside the same trust and billing boundaries as the data.

## Decision

All models used by CloseAgent - LLM and embeddings - are cloud services,
accessed only through the model gateway:

- **Primary: Azure OpenAI.** The Microsoft side of the estate; Entra ID
  identity, private networking, and the Step 7 Azure deployment keep data
  inside one boundary.
- **Secondary: Databricks Model Serving.** Models served inside the same
  platform that holds the Databricks marts, under Unity Catalog
  governance. A second, real cloud provider keeps the gateway's routing,
  fallback, and cost/latency comparison honest - the role the Triton
  endpoint was originally cast in.

The self-hosted Triton endpoint is **not** a CloseAgent provider. The
Triton project stands on its own as prior work; its role here is the
operating experience that informs this decision.

During development, before the Azure account exists, OpenAI direct sits
behind the gateway as the stand-in provider (amended 2026-12-12; the
original stand-in was Gemini's free tier). It serves the same embedding
model family as Azure OpenAI, so it is configuration, not architecture:
the production target is Azure OpenAI, swapped in at Step 7 with a
re-index.

## Consequences

- Gateway design is unchanged: provider interface, routing, cost and
  latency logging all stand. Only the provider list changes.
- Step 5 scope simplifies: no Triton endpoint to stand up, secure, or
  keep alive for the agent to call.
- The interview position strengthens: cloud-first model consumption is
  the conglomerate default, and the self-hosting tradeoffs can be argued
  from first-hand operating experience rather than preference.
- Accepted cost: per-call cloud pricing and dependence on the providers'
  model catalogs and quotas, in exchange for zero inference-tier
  operations.
