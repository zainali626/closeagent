"""CloseAgent HTTP API - the agent as a service, not a script.

Run locally:
    uvicorn closeagent.api:app --port 8000
Or via the Dockerfile. In production this container runs on the
company's standard platform (Azure Container Apps for a Microsoft
shop) with secrets in the platform vault and identity from Entra ID.

Endpoints:
    GET  /health                 - liveness probe
    POST /ask   {question, role} - answer, or a draft awaiting approval
    POST /approve {thread_id, decision} - approve/reject a draft
        (ADR-001 Decision 4: nothing enters the close package
        without a human decision)
"""

import uuid

from fastapi import FastAPI
from langgraph.types import Command
from pydantic import BaseModel

from closeagent.agent import RECURSION_LIMIT, build_graph, initial_state

app = FastAPI(title="CloseAgent")
graph = build_graph()


class AskRequest(BaseModel):
    question: str
    role: str = "corporate_accounting"


class ApproveRequest(BaseModel):
    thread_id: str
    decision: str  # "approve" or "reject"


def _config(thread_id: str) -> dict:
    return {
        "configurable": {"thread_id": thread_id},
        "recursion_limit": RECURSION_LIMIT,
    }


def _respond(thread_id: str, result: dict) -> dict:
    if "__interrupt__" in result:
        return {
            "thread_id": thread_id,
            "status": "awaiting_approval",
            "draft": result["__interrupt__"][0].value["draft"],
        }
    answer = [m for m in result["messages"] if m["role"] == "assistant"][-1]
    return {"thread_id": thread_id, "status": "answered", "answer": answer["content"]}


@app.get("/health")
def health() -> dict:
    return {"status": "ok"}


@app.post("/ask")
def ask(request: AskRequest) -> dict:
    thread_id = str(uuid.uuid4())
    result = graph.invoke(
        initial_state(request.question, request.role), _config(thread_id)
    )
    return _respond(thread_id, result)


@app.post("/approve")
def approve(request: ApproveRequest) -> dict:
    decision = "approve" if request.decision == "approve" else "reject"
    result = graph.invoke(Command(resume=decision), _config(request.thread_id))
    return _respond(request.thread_id, result)
