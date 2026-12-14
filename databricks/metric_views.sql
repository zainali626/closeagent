-- CloseAgent - Databricks semantic layer (Step 3, second half)
-- Unity Catalog metric views over the six verified marts in
-- workspace.closeagent. This is the Databricks host for ADR-001
-- Decision 1 ("one definition of every number"); ADR-003 made
-- Databricks the sole data platform (Fabric removed).
--
-- Syntax verified against Databricks docs (metric views need
-- Databricks Runtime 16.4+; YAML version 1.1; measures are read
-- back through the MEASURE() function). NOT yet run on Zain's
-- Free Edition workspace - the first CREATE is the live test.
--
-- Every verification query below must reproduce the planted
-- answers already proven on the marts (see databricks/port.sql):
--   Oct professional services (acct 6100) ..... 51,468,108.90
--   NP-SOFT software subscriptions variance ... +100.00%
--   Chicago inventory gap ..................... 48,500,000.00
--   Bank rec exception rows ................... 3
--   Tax provision change Q2 -> Q3 ............. 375,000,000.00
--   Intercompany mismatch (total) ............. 1,650,000.00
--     (NP-SOFT due-from 66,000,000 vs NP-ENERGY due-to 64,350,000)

-- =====================================================================
-- 1. Account balances - the headline semantic view
-- =====================================================================
CREATE OR REPLACE VIEW workspace.closeagent.mv_account_balances
WITH METRICS
LANGUAGE YAML
AS $$
version: 1.1
comment: "Governed account balance measures - one definition of every balance number"
source: workspace.closeagent.fct_account_balances
fields:
  - name: Entity
    expr: entity
  - name: Account
    expr: account_id
  - name: Account Name
    expr: account_name
  - name: Account Type
    expr: account_type
  - name: Period
    expr: period
measures:
  - name: Total Debits
    expr: SUM(total_debits)
  - name: Total Credits
    expr: SUM(total_credits)
  - name: Net Change
    expr: SUM(net_change)
$$;

-- Verify: October professional services must be 51,468,108.90
SELECT Period, MEASURE(`Net Change`) AS net_change
FROM workspace.closeagent.mv_account_balances
WHERE Account = '6100' AND Period = '2026-10'
GROUP BY Period;

-- =====================================================================
-- 2. Variance (actual vs budget, Expense accounts only in the mart)
-- =====================================================================
CREATE OR REPLACE VIEW workspace.closeagent.mv_variance
WITH METRICS
LANGUAGE YAML
AS $$
version: 1.1
comment: "Actual vs budget variance measures; Variance Pct is derived from measures, never summed"
source: workspace.closeagent.fct_variance
fields:
  - name: Entity
    expr: entity
  - name: Account
    expr: account_id
  - name: Account Name
    expr: account_name
  - name: Period
    expr: period
measures:
  - name: Actual Amount
    expr: SUM(actual_amount)
  - name: Budget Amount
    expr: SUM(budget_amount)
  - name: Variance Amount
    expr: SUM(variance_amount)
  - name: Variance Pct
    expr: MEASURE(`Variance Amount`) / MEASURE(`Budget Amount`) * 100
$$;

-- Verify: the NP-SOFT duplicate row must show Variance Pct = 100.00
-- (filter to the same NP-SOFT expense row that returned +100.00
-- in the fct_variance check in port.sql)
SELECT Entity, `Account Name`, MEASURE(`Variance Pct`) AS variance_pct
FROM workspace.closeagent.mv_variance
WHERE Entity = 'NP-SOFT'
GROUP BY Entity, `Account Name`;

-- =====================================================================
-- 3. Inventory reconciliation
-- =====================================================================
CREATE OR REPLACE VIEW workspace.closeagent.mv_inventory_reconciliation
WITH METRICS
LANGUAGE YAML
AS $$
version: 1.1
comment: "GL control vs subledger by location; Difference is derived from measures"
source: workspace.closeagent.fct_inventory_reconciliation
fields:
  - name: Location
    expr: location
measures:
  - name: GL Balance
    expr: SUM(gl_balance)
  - name: Subledger Total
    expr: SUM(subledger_total)
  - name: Difference
    expr: MEASURE(`GL Balance`) - MEASURE(`Subledger Total`)
$$;

-- Verify: Chicago difference must be 48,500,000.00
SELECT Location, MEASURE(`Difference`) AS difference
FROM workspace.closeagent.mv_inventory_reconciliation
GROUP BY Location;

-- =====================================================================
-- 4. Intercompany
-- =====================================================================
CREATE OR REPLACE VIEW workspace.closeagent.mv_intercompany
WITH METRICS
LANGUAGE YAML
AS $$
version: 1.1
comment: "Due-from / due-to affiliates; Mismatch is the cross-entity gap"
source: workspace.closeagent.fct_intercompany
fields:
  - name: Entity
    expr: entity
measures:
  - name: Due From Affiliates
    expr: SUM(due_from_affiliates)
  - name: Due To Affiliates
    expr: SUM(due_to_affiliates)
  - name: Mismatch
    expr: MEASURE(`Due From Affiliates`) - MEASURE(`Due To Affiliates`)
$$;

-- Verify: ungrouped Mismatch must be 1,650,000.00
-- (66,000,000 due-from NP-SOFT vs 64,350,000 due-to NP-ENERGY)
SELECT MEASURE(`Mismatch`) AS mismatch
FROM workspace.closeagent.mv_intercompany;

-- =====================================================================
-- 5. Bank reconciliation exceptions
-- =====================================================================
CREATE OR REPLACE VIEW workspace.closeagent.mv_bank_rec_exceptions
WITH METRICS
LANGUAGE YAML
AS $$
version: 1.1
comment: "Count of amount buckets where GL and bank counts disagree (Oct 2026 cash)"
source: workspace.closeagent.fct_bank_rec_exceptions
fields:
  - name: Amount
    expr: amount
measures:
  - name: Exception Rows
    expr: COUNT(1)
  - name: GL Count
    expr: SUM(gl_count)
  - name: Bank Count
    expr: SUM(bank_count)
$$;

-- Verify: Exception Rows must be 3
SELECT MEASURE(`Exception Rows`) AS exception_rows
FROM workspace.closeagent.mv_bank_rec_exceptions;

-- =====================================================================
-- 6. Tax provision
-- =====================================================================
CREATE OR REPLACE VIEW workspace.closeagent.mv_tax_provision
WITH METRICS
LANGUAGE YAML
AS $$
version: 1.1
comment: "Quarterly tax provision; Change is derived from measures"
source: workspace.closeagent.fct_tax_provision
fields:
  - name: Entity
    expr: entity
measures:
  - name: Q2 Provision
    expr: SUM(q2_provision)
  - name: Q3 Provision
    expr: SUM(q3_provision)
  - name: Change Amount
    expr: MEASURE(`Q3 Provision`) - MEASURE(`Q2 Provision`)
$$;

-- Verify: ungrouped Change Amount must be 375,000,000.00
SELECT MEASURE(`Change Amount`) AS change_amount
FROM workspace.closeagent.mv_tax_provision;
