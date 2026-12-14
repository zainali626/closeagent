# CloseAgent

A governed AI agent for month-end close, built as an enterprise AI
transformation pilot. A finance user asks questions and gets work done
at close - variance explanations, policy lookups, account analysis.
Every answer is computed from governed data, cited, evaluated, and
costed. Nothing drafted for the close package becomes final without a
human approval decision.

## Architecture

Decisions are recorded as ADRs (`docs/adr/`); the diagram is in
`docs/architecture.md`.

1. **Data foundation** - synthetic conglomerate close data (NorthPeak,
   nine entities, Koch-scale dollars) modeled in dbt on DuckDB: 8
   staging models, 6 marts, tested. The same models were ported to
   Databricks (Unity Catalog, serverless SQL warehouse) at
   1,000,000-line scale and reproduced every planted answer exactly.
2. **Semantic layer** - Unity Catalog metric views over the six
   Databricks marts (`databricks/metric_views.sql`). One governed
   definition of every number (ADR-001 Decision 1); all six views
   verified against known answers.
3. **Knowledge layer** - five close SOPs chunked and embedded behind
   the model gateway; retrieval is permission-aware, filtered by role
   before ranking (ADR-001 Decision 5). Verified: the tax policy is
   invisible to the `ap` role and the top hit for the `tax` role.
   A finance ontology (`docs/ontology.yaml`) maps entities, accounts,
   concepts, and marts.
4. **Model gateway** - every model call goes through one module
   (`src/closeagent/gateway.py`) that logs provider, model, tokens,
   estimated cost, and latency per call. Provider is configuration:
   OpenAI for development, Azure OpenAI as the production target
   (ADR-002), Databricks Model Serving documented as secondary.
5. **Agent** - LangGraph state machine with three tools (read-only
   SQL over the marts, role-filtered policy search, calculator) and a
   human-approval interrupt for drafted close-package content
   (ADR-001 Decision 4). Served as a CLI (`scripts/ask.py`) and an
   HTTP API (`src/closeagent/api.py`, Dockerfile included).
6. **Evaluation & governance** - the 12 pilot questions form a gold
   dataset scored against planted known answers
   (`evals/gold.yaml`, `scripts/run_evals.py`); evals gate every
   change (ADR-001 Decision 2). Score progression through diagnosed
   fixes: 3/12 to 11/12, stable at 10-11/12.
7. **Transformation pack** - UAT pack, rollout/adoption plan, and ROI
   model in `docs/transformation/`. CI runs lint, tests, dbt
   seed/run/test, and a Docker build on every push.

## Dataset honesty

The data is synthetic, generated with planted storylines (duplicate
journal, unreversed accrual, intercompany mismatch, inventory gap,
missing submissions) that serve as a known-answer test oracle - the
same role seeded exceptions play in UAT. Dollar amounts are
conglomerate-scale; journal line counts are business-unit scale,
scaled to 1,000,000 lines for the Databricks port. No real company
data is used anywhere.

## Run it

```bash
pip install -r requirements.txt
export OPENAI_API_KEY=...        # never commit keys

# Build the data foundation and SOP index
cd dbt && dbt seed --profiles-dir . && dbt run --profiles-dir . && cd ..
python scripts/build_index.py

# Ask the agent (drafts pause for approval in the terminal)
python scripts/ask.py "Why is professional services over budget in October 2026?"
python scripts/ask.py "Draft the flux commentary for account 6100 for October 2026"

# Run the eval gate
python scripts/run_evals.py

# Serve the API
uvicorn closeagent.api:app --port 8000   # PYTHONPATH=src
docker build -t closeagent .
docker run -p 8000:8000 -e OPENAI_API_KEY=... -v "$PWD/data:/app/data" closeagent
```

Provider switch (production target): set `CLOSEAGENT_PROVIDER=azure`
plus `AZURE_OPENAI_ENDPOINT`, `AZURE_OPENAI_API_KEY`, and deployment
names. No code changes; re-run the eval gate against the new provider
before cutover.

## Future work

- **Azure deployment** - container on Azure Container Apps with Entra
  ID identity and Key Vault secrets; Azure OpenAI provider swap
  verified by the eval gate. The packaging (Dockerfile, API, CI image
  build) is done; the account/deployment leg is next.
- **MCP server** - expose the close tools (mart SQL, policy search) as
  an MCP server when a second consumer exists. The tools already sit
  behind one dispatch function, so the seam is ready; building it for
  a single consumer would be speculative generality.
