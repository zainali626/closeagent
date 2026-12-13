# ADR-003: Single data platform - Fabric removed, Databricks only

Status: accepted 2026-12-12 (Zain). Follows the same architect review that
produced ADR-002 (cloud-only models): every component in the stack must
earn its place, and nothing is added just to learn it.

## Context

The original Step 3 plan ported the dbt marts to two platforms: Databricks
and Microsoft Fabric. The Fabric sprint was then blocked for weeks on
tenant signup (a work account is required; card validation rejected every
attempt), and the design was re-examined in the meantime:

- ADR-001 Decision 1 requires the agent to read from a semantic model.
  Databricks Unity Catalog metric views provide that semantic layer, on
  the platform where the marts already live and are verified.
- Fabric's remaining candidate role was the BI/semantic tier for a
  Power BI estate. This system has no BI consumer: the agent is the
  consumer. A tier with no consumer is not architecture, it is inventory.
- Everything the design needs from a data platform - warehouse, Delta
  storage, governed semantic definitions, and (per ADR-002) a secondary
  model provider via Model Serving - Databricks already provides.

Learning Fabric is a legitimate goal, but it belongs in a project where
Fabric is the subject, not bolted onto this stack as a second copy of
everything.

## Decision

Databricks is the sole data platform for CloseAgent:

- Marts in Unity Catalog (Delta), queried through the Serverless SQL
  Warehouse - already built and verified against the planted answers.
- Semantic layer as Unity Catalog metric views over the marts,
  satisfying ADR-001 Decision 1.
- Databricks Model Serving remains the gateway's secondary model
  provider (ADR-002).

DuckDB stays as the local development engine for dbt. Microsoft Fabric
is removed from the design. If a Power BI consumer ever becomes a real
requirement, that is a new decision with its own ADR.

## Consequences

- Step 3 reduces to one deliverable: metric views over the six marts,
  verified against the planted answers. No tenant, no trial clock, no
  external dependency.
- The portability claim narrows to what is true: the same dbt models run
  unchanged locally on DuckDB and in Databricks. That is a smaller claim
  than "three platforms," and it is the honest one.
- The stack now reads the way a conglomerate architect would draw it for
  a single-estate system: one data platform, one semantic layer, cloud
  models behind a gateway, an agent and BI as consumers of the same
  governed definitions.
