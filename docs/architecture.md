# CloseAgent - Architecture

Status key: ✅ built · 🔨 in progress · 🔜 planned

```mermaid
flowchart TB
    subgraph SRC["SOURCE DATA - NorthPeak (synthetic, Koch-scale dollars)"]
        RAW["8 raw CSVs<br/>840 GL lines"]
        SCALED["Scaled copy<br/>1,000,000 GL lines"]
    end

    subgraph DATA["DATA FOUNDATION - dbt Core + DuckDB ✅"]
        STG["8 staging models"]
        MARTS["6 marts"]
        RAW --> STG --> MARTS
        SCALED -.-> STG
    end

    subgraph PLAT["PLATFORM - Databricks (ADR-003)"]
        DBX["Databricks ✅<br/>Unity Catalog - Delta<br/>Serverless SQL Warehouse"]
        SEM["Metric views ✅<br/>semantic layer"]
        MARTS --> DBX
        MARTS --> SEM
    end

    subgraph KNOW["KNOWLEDGE LAYER - Step 4 ✅"]
        SOPS["5 SOP policies ✅"]
        EMB["Embeddings API<br/>via model gateway"]
        IDX["Vector index<br/>with source citations"]
        ONT["Finance ontology"]
        PERM["Permission filter - ADR-001"]
        SOPS --> EMB --> IDX
        ONT --- IDX
        PERM --- IDX
    end

    subgraph GW["MODEL GATEWAY - cloud models only (ADR-002)"]
        GWI["Provider interface<br/>cost + latency logging"]
        AZO["Azure OpenAI<br/>primary provider"]
        DBM["Databricks Model Serving<br/>secondary provider"]
        GWI --> AZO
        GWI --> DBM
    end

    subgraph AGENT["AGENT - Step 5 ✅ LangGraph"]
        TOOLS["SQL tool - Doc search - Calculator"]
        HUMAN["Human-approval step"]
        TOOLS --> HUMAN
    end

    subgraph GOV["EVALS + GOVERNANCE - Step 6 ✅"]
        GOLD["Gold dataset<br/>planted answers = ground truth"]
        EVAL["Eval harness - Guardrails"]
        GOLD --> EVAL
    end

    subgraph OPS["DEVOPS + DELIVERY"]
        GH["GitHub ✅<br/>CI: ruff + pytest + dbt + Docker - CodeQL"]
        AZ["Azure deployment - Step 7 🔜"]
        PACK["Transformation pack ✅<br/>UAT - Rollout plan - ROI model"]
    end

    MARTS --> TOOLS
    DBX --> TOOLS
    SEM --> TOOLS
    IDX --> TOOLS
    EMB --> GWI
    GWI --> TOOLS
    AGENT --> EVAL
    EVAL ~~~ GH
```
