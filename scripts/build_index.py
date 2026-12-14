"""Build the SOP search index: chunk the policies, embed them, save both.

Run from the project root:  python scripts/build_index.py
Output: data/index/chunks.json (chunk text + source metadata) and
data/index/embeddings.npy (one vector per chunk, same order). The index
is derived data - it is gitignored and rebuilt whenever the SOPs change.
"""

import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from closeagent.embeddings import embed_texts

SOPS_DIR = Path("docs/sops")
INDEX_DIR = Path("data/index")

# ADR-001 Decision 5: retrieval respects permissions. Each policy carries
# the roles allowed to see it; search filters on these labels before any
# ranking happens, so a restricted document never reaches the model.
DOC_ROLES = {
    "accrual_policy.md": ["corporate_accounting", "entity_controller", "ap"],
    "close_calendar_and_flux.md": [
        "corporate_accounting",
        "entity_controller",
        "tax",
        "ap",
    ],
    "inventory_reconciliation_policy.md": ["corporate_accounting", "entity_controller"],
    "tax_provision_process.md": ["corporate_accounting", "tax"],
    "professional_services_policy.md": ["corporate_accounting", "entity_controller", "ap"],
}


def chunk_document(path: Path) -> list[dict]:
    """Split one SOP into one chunk per ## section."""
    lines = path.read_text(encoding="utf-8").splitlines()
    title = path.stem
    for line in lines:
        if line.startswith("# "):
            title = line[2:].strip()
            break
    chunks: list[dict] = []
    section = "Overview"
    body: list[str] = []
    for line in lines:
        if line.startswith("## "):
            text = "\n".join(body).strip()
            if text:
                chunks.append(
                    {"doc": path.name, "title": title, "section": section, "text": text}
                )
            section = line[3:].strip()
            body = []
        else:
            body.append(line)
    text = "\n".join(body).strip()
    if text:
        chunks.append({"doc": path.name, "title": title, "section": section, "text": text})
    return chunks


def main() -> None:
    docs = sorted(SOPS_DIR.glob("*.md"))
    chunks: list[dict] = []
    for path in docs:
        chunks.extend(chunk_document(path))
    for chunk in chunks:
        chunk["roles"] = DOC_ROLES[chunk["doc"]]
    print(f"{len(chunks)} chunks from {len(docs)} documents")
    texts = [f"{c['title']} - {c['section']}\n{c['text']}" for c in chunks]
    vectors = np.array(embed_texts(texts), dtype=np.float32)
    INDEX_DIR.mkdir(parents=True, exist_ok=True)
    (INDEX_DIR / "chunks.json").write_text(
        json.dumps(chunks, indent=2), encoding="utf-8"
    )
    np.save(INDEX_DIR / "embeddings.npy", vectors)
    print(f"index saved: {vectors.shape[0]} vectors x {vectors.shape[1]} dimensions")


if __name__ == "__main__":
    main()
