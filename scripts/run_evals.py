"""Run the gold-dataset evals - ADR-001 Decision 2: evals gate every change.

Run from the project root:
    python scripts/run_evals.py

Each pilot question runs through the real agent (real SQL, real policy
search, real model calls through the gateway). Drafts are auto-approved
so the harness can score the drafted content. Exit code is nonzero if
any case fails, so CI can gate on it.
"""

import re
import sys
import uuid
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

import yaml
from langgraph.errors import GraphRecursionError
from langgraph.types import Command
from openai import APIError

from closeagent.agent import RECURSION_LIMIT, build_graph, initial_state

GOLD_PATH = Path(__file__).resolve().parents[1] / "evals" / "gold.yaml"


def run_case(graph, case: dict) -> str:
    config = {
        "configurable": {"thread_id": str(uuid.uuid4())},
        "recursion_limit": RECURSION_LIMIT,
    }
    try:
        result = graph.invoke(
            initial_state(case["question"], case.get("role", "corporate_accounting")),
            config,
        )
        while "__interrupt__" in result:
            result = graph.invoke(Command(resume="approve"), config)
    except (GraphRecursionError, APIError) as exc:
        return f"ERROR: {type(exc).__name__}: {exc}"
    return [m for m in result["messages"] if m["role"] == "assistant"][-1]["content"]


def check(case: dict, answer: str) -> list[str]:
    failures = []
    for pattern in case.get("must_contain", []):
        if not re.search(pattern, answer, re.IGNORECASE):
            failures.append(f"missing: {pattern}")
    for pattern in case.get("must_not_contain", []):
        if re.search(pattern, answer, re.IGNORECASE):
            failures.append(f"should not contain: {pattern}")
    return failures


def main() -> int:
    cases = yaml.safe_load(GOLD_PATH.read_text(encoding="utf-8"))
    graph = build_graph()
    passed = 0
    for case in cases:
        print(f"running {case['id']}...", flush=True)
        answer = run_case(graph, case)
        failures = check(case, answer)
        if failures:
            print(f"FAIL {case['id']}: {'; '.join(failures)}")
            print(f"  answer: {answer[:1200]}\n")
        else:
            passed += 1
            print(f"PASS {case['id']}")
    print(f"\n{passed}/{len(cases)} passed")
    return 0 if passed == len(cases) else 1


if __name__ == "__main__":
    sys.exit(main())
