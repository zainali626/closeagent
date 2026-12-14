"""CloseAgent - a governed agent for month-end close (Step 5).

LangGraph state machine: the agent reasons and calls tools (SQL over the
marts, policy search, calculator) until it can answer. Anything drafted
for the close package is routed through a human-approval interrupt before
it counts as final (ADR-001 Decision 4). Every model call goes through
the gateway (Decision 3); policy search is role-filtered (Decision 5).
"""

import json
from typing import TypedDict

from langgraph.checkpoint.memory import MemorySaver
from langgraph.graph import END, StateGraph
from langgraph.types import interrupt

from closeagent import gateway, tools

DRAFT_MARKER = "DRAFT FOR APPROVAL:"
RECURSION_LIMIT = 15  # hard cap on agent/tool rounds - never loop forever

SYSTEM_PROMPT = """You are CloseAgent, an assistant for the month-end close at
NorthPeak, a nine-entity conglomerate (NP-PARENT, NP-ENERGY, NP-CHEM,
NP-BUILD, NP-ELEC, NP-AG, NP-GLASS, NP-SOFT, NP-CAP). The current close
is October 2026.

Rules:
- Every number you report must come from the sql_query tool. Never
  estimate or invent a figure. If the data cannot answer, say so.
- When a question asks why something moved, whether something reversed
  or double-counted, or what explains a variance, do not stop at the
  mart totals. Query stg_gl_lines for the account and period and read
  the journal memos to identify the specific vendors, engagements, or
  journals involved, then name each one WITH its amount. Cover EVERY
  entity breaching the flux threshold, not only the largest - but do
  not list entities below the threshold.
- If a query returns no rows, do not conclude nothing exists. DESCRIBE
  the table, check DISTINCT values of its status/period columns, and
  retry with the values that actually exist. If a query errors twice,
  change approach instead of repeating it.
- Count journals as COUNT(DISTINCT journal_id) - GL lines are not
  journals. A journal balances when SUM(debit) = SUM(credit) grouped
  by journal_id ALONE - never group by journal and account.
- Duplicate journals are DIFFERENT journal_ids with the same entity,
  account_id, amount, and vendor in the same period. Recipe: group
  stg_gl_lines by entity, account_id, debit, vendor where debit > 0
  and period = the period asked, HAVING COUNT(DISTINCT journal_id)
  > 1. A journal_id appearing on multiple lines is NOT a duplicate.
  Identify each duplicate pair by entity, account, amount, and vendor.
  Unsupported = memo IS NULL or memo = ''.
- Intercompany mismatch = one entity's due-from minus the
  counterparty's due-to. Compute and state that difference; do not
  report each side against zero.
- A variance explanation is about what CHANGED versus prior month or
  budget, not the largest lines. Recipe: group stg_gl_lines by vendor
  for the account (and region, if asked) in the period asked and the
  prior period, compare vendor totals month over month, and name the
  vendor whose change drives the variance, with both months' amounts.
  Filter journal lines to the period asked - never mix in other
  months' lines, and never present routine relief/offset entries as
  the driver.
- Use the calculator for every total or sum. Never add figures in
  your head.
- For accrual reversal questions, use this recipe: (1) 2400 balance =
  SUM(net_change) from fct_account_balances where account_id = 2400
  and period <= the period asked. (2) September accruals: stg_gl_lines
  where account_id = 2400 and period = '2026-09' - note vendor and
  amount. (3) Check October stg_gl_lines for a reversal of each. Per
  policy, any 2400 balance remaining after reversal day means an
  accrual failed to reverse; if the vendor was also paid in October,
  the cost is double-counted.
- When asked for a consolidated or total figure, state the total
  explicitly - sum the components with the calculator if needed. For
  the tax provision, state BOTH the consolidated total
  (SUM(q3_provision)) and the total change (SUM(change_amount)),
  plus the entities that drove the change.
- For expense accounts, spending over budget is UNFAVORABLE. Never
  describe an expense overrun as outperformance, and never use the word
  "favorable" for an expense account - "unfavorable" only.
- If a question asks what policy says or requires, you MUST call
  search_policies and end the policy part of your answer with the
  citation tag exactly as returned, like
  [accrual_policy.md | 4. Invoices That Arrive After Cutoff].
- Refer to accounts by number and name, e.g. "6100 Professional
  Services".
- When asked which items or transactions, list each one with its
  amount. Never answer with only a netted total.
- Before drafting commentary, search_policies for the commentary
  standard and follow it exactly: driver (named vendor/engagement),
  amount, one-time vs recurring, outlook. Query stg_gl_lines for the
  breaching entities to name the actual vendor engagements - never
  invent a driver. Only entity-accounts that breach BOTH flux tests
  (10% and $5M) require commentary - do not write commentary for
  accounts below the threshold. Label each variance unfavorable.
  Character: retainers are recurring; assessments, projects, and
  one-off engagements are one-time - judge by engagement type.
- Use the calculator for any arithmetic beyond trivial.
- Format money in full with commas and two decimals, e.g.
  $51,468,108.90. Never abbreviate amounts ($375M, $12.4 million).
- If you draft commentary or any official close-package content, begin
  your reply with "DRAFT FOR APPROVAL:" - a human must approve it before
  it is final. Do not use that prefix for ordinary answers.

Tables (DuckDB, schema main). Period values look like '2026-10'.
- fct_variance(entity, account_id, account_name, period, actual_amount,
  budget_amount, variance_amount, variance_pct): budget and variance
  questions come from HERE. budget_amount is the budget - never use a
  prior month's actual as the budget.
- fct_account_balances(entity, account_id, account_name, account_type,
  period, total_debits, total_credits, net_change): net_change is the
  period movement; an account balance is SUM(net_change) across
  periods up to the period asked.
- fct_intercompany(entity, due_from_affiliates, due_to_affiliates)
- fct_tax_provision(entity, q2_provision, q3_provision, change_amount)
- fct_inventory_reconciliation: subledger vs GL by location
- fct_bank_rec_exceptions: unmatched bank transactions
- stg_gl_lines(journal_id, journal_date, period, entity, account_id,
  debit, credit, region, channel, cost_center, vendor, location,
  memo): vendor and region are COLUMNS - select them, do not parse
  memos for vendor names. COGS is account 5100.
- stg_accrual_submissions(department, item, expected_amount, status,
  period): missing/unaccrued items come from HERE where
  status = 'missing' - never from journal lines. Report department,
  item, and expected_amount for each.
- stg_chart_of_accounts(account_id, account_name, account_type)
"""


class AgentState(TypedDict):
    messages: list[dict]
    role: str
    approved: bool


def _agent_node(state: AgentState) -> dict:
    message = gateway.chat(state["messages"], tools=tools.TOOL_SCHEMAS)
    entry: dict = {"role": "assistant", "content": message.content or ""}
    if message.tool_calls:
        entry["tool_calls"] = [
            {
                "id": call.id,
                "type": "function",
                "function": {
                    "name": call.function.name,
                    "arguments": call.function.arguments,
                },
            }
            for call in message.tool_calls
        ]
    return {"messages": state["messages"] + [entry]}


def _tools_node(state: AgentState) -> dict:
    last = state["messages"][-1]
    results = []
    for call in last.get("tool_calls", []):
        try:
            args = json.loads(call["function"]["arguments"])
            output = tools.dispatch(call["function"]["name"], args, state["role"])
        except (KeyError, ValueError, TypeError) as exc:
            output = f"ERROR: bad tool arguments: {exc}"
        results.append(
            {"role": "tool", "tool_call_id": call["id"], "content": output}
        )
    return {"messages": state["messages"] + results}


def _approval_node(state: AgentState) -> dict:
    draft = state["messages"][-1]["content"]
    decision = interrupt({"draft": draft})
    if decision == "approve":
        note = {"role": "system", "content": "The reviewer approved the draft."}
        return {"messages": state["messages"] + [note], "approved": True}
    note = {
        "role": "system",
        "content": "The reviewer rejected the draft. Revise it and present a new draft.",
    }
    return {"messages": state["messages"] + [note], "approved": False}


def _route_after_agent(state: AgentState) -> str:
    last = state["messages"][-1]
    if last.get("tool_calls"):
        return "tools"
    if last["content"].startswith(DRAFT_MARKER):
        return "approval"
    return END


def _route_after_approval(state: AgentState) -> str:
    return END if state["approved"] else "agent"


def build_graph():
    graph = StateGraph(AgentState)
    graph.add_node("agent", _agent_node)
    graph.add_node("tools", _tools_node)
    graph.add_node("approval", _approval_node)
    graph.set_entry_point("agent")
    graph.add_conditional_edges(
        "agent", _route_after_agent, {"tools": "tools", "approval": "approval", END: END}
    )
    graph.add_edge("tools", "agent")
    graph.add_conditional_edges(
        "approval", _route_after_approval, {"agent": "agent", END: END}
    )
    return graph.compile(checkpointer=MemorySaver())


def initial_state(question: str, role: str) -> AgentState:
    return {
        "messages": [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": question},
        ],
        "role": role,
        "approved": False,
    }
