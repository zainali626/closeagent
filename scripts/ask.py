"""Ask CloseAgent a close question.

Run from the project root:
    python scripts/ask.py "Why is professional services over budget in October?"
    python scripts/ask.py "Draft the flux commentary for account 6100" --role ap

Drafts for the close package pause for your approval in the terminal
(ADR-001 Decision 4). Every model call is logged by the gateway to
data/gateway_log.jsonl with tokens, cost, and latency.
"""

import argparse
import sys
import uuid
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from langgraph.types import Command

from closeagent.agent import RECURSION_LIMIT, build_graph, initial_state


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("question")
    parser.add_argument("--role", default="corporate_accounting")
    args = parser.parse_args()

    graph = build_graph()
    config = {
        "configurable": {"thread_id": str(uuid.uuid4())},
        "recursion_limit": RECURSION_LIMIT,
    }
    result = graph.invoke(initial_state(args.question, args.role), config)

    while "__interrupt__" in result:
        draft = result["__interrupt__"][0].value["draft"]
        print("\n--- DRAFT AWAITING APPROVAL ---")
        print(draft)
        answer = input("\nApprove this draft? [y/n] ").strip().lower()
        decision = "approve" if answer == "y" else "reject"
        result = graph.invoke(Command(resume=decision), config)

    final = [m for m in result["messages"] if m["role"] == "assistant"][-1]
    print("\n--- ANSWER ---")
    print(final["content"])


if __name__ == "__main__":
    main()
