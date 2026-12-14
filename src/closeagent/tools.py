"""The agent's three tools: SQL over the marts, policy search, calculator.

Numbers come from SQL against the dbt marts (ADR-001 Decision 1 - defined,
tested metrics, never invented). Policy answers come from the SOP index
with role filtering applied before ranking (Decision 5). The calculator
keeps arithmetic out of the model's head.
"""

import ast
import json
import operator
from pathlib import Path

import numpy as np

from closeagent.embeddings import embed_texts

DB_PATH = Path("data/closeagent.duckdb")
INDEX_DIR = Path("data/index")
MAX_ROWS = 50

TOOL_SCHEMAS = [
    {
        "type": "function",
        "function": {
            "name": "sql_query",
            "description": (
                "Run a read-only SQL query against the close database "
                "(DuckDB, schema main). Use DESCRIBE <table> first if you "
                "are unsure of a table's columns."
            ),
            "parameters": {
                "type": "object",
                "properties": {"query": {"type": "string"}},
                "required": ["query"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "search_policies",
            "description": (
                "Search the close policy documents (SOPs) for the rule "
                "that governs a situation. Returns passages with their "
                "source document and section for citation."
            ),
            "parameters": {
                "type": "object",
                "properties": {"question": {"type": "string"}},
                "required": ["question"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "calculator",
            "description": "Evaluate an arithmetic expression, e.g. '51468108.90 / 42000000 - 1'.",
            "parameters": {
                "type": "object",
                "properties": {"expression": {"type": "string"}},
                "required": ["expression"],
            },
        },
    },
]

_READ_ONLY_PREFIXES = ("SELECT", "WITH", "DESCRIBE", "SHOW")


def run_sql(query: str) -> str:
    stripped = query.strip().rstrip(";")
    if not stripped.upper().startswith(_READ_ONLY_PREFIXES):
        return "ERROR: only read-only queries (SELECT / WITH / DESCRIBE / SHOW) are allowed."
    import duckdb

    con = duckdb.connect(str(DB_PATH), read_only=True)
    try:
        rows = con.execute(stripped).fetchmany(MAX_ROWS)
        columns = [d[0] for d in con.description]
    except duckdb.Error as exc:  # surface the database's own error to the agent
        return f"ERROR: {exc}"
    finally:
        con.close()
    lines = [" | ".join(columns)]
    lines += [" | ".join(str(value) for value in row) for row in rows]
    return "\n".join(lines)


_index_cache: dict = {}


def _load_index() -> tuple[list[dict], np.ndarray]:
    if "chunks" not in _index_cache:
        _index_cache["chunks"] = json.loads(
            (INDEX_DIR / "chunks.json").read_text(encoding="utf-8")
        )
        _index_cache["vectors"] = np.load(INDEX_DIR / "embeddings.npy")
    return _index_cache["chunks"], _index_cache["vectors"]


def search_policies(question: str, role: str) -> str:
    chunks, vectors = _load_index()
    visible = [i for i, c in enumerate(chunks) if role in c["roles"]]
    if not visible:
        return f"No policies are visible to role '{role}'."
    chunks = [chunks[i] for i in visible]
    vectors = vectors[visible]
    query = np.array(embed_texts([question])[0], dtype=np.float32)
    scores = vectors @ query / (np.linalg.norm(vectors, axis=1) * np.linalg.norm(query))
    passages = []
    for idx in np.argsort(scores)[::-1][:3]:
        chunk = chunks[int(idx)]
        passages.append(
            f"[{chunk['doc']} | {chunk['section']}]\n{chunk['text'][:800]}"
        )
    return "\n\n".join(passages)


_OPS = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.USub: operator.neg,
}


def _eval_node(node: ast.AST) -> float:
    if isinstance(node, ast.Expression):
        return _eval_node(node.body)
    if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
        return float(node.value)
    if isinstance(node, ast.BinOp) and type(node.op) in _OPS:
        return _OPS[type(node.op)](_eval_node(node.left), _eval_node(node.right))
    if isinstance(node, ast.UnaryOp) and type(node.op) in _OPS:
        return _OPS[type(node.op)](_eval_node(node.operand))
    raise ValueError("unsupported expression")


def calculator(expression: str) -> str:
    try:
        return str(_eval_node(ast.parse(expression, mode="eval")))
    except (ValueError, SyntaxError, ZeroDivisionError, OverflowError) as exc:
        return f"ERROR: {exc}"


def dispatch(name: str, args: dict, role: str) -> str:
    if name == "sql_query":
        return run_sql(args["query"])
    if name == "search_policies":
        return search_policies(args["question"], role)
    if name == "calculator":
        return calculator(args["expression"])
    return f"ERROR: unknown tool '{name}'"
