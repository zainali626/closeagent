"""Ask the SOP index a question and get the closest policy passages back.

Run from the project root:
    python scripts/search_sops.py "what happens if an invoice arrives after cutoff?"
    python scripts/search_sops.py "how is the tax provision consolidated?" --role ap

With --role, chunks the role may not see are filtered out BEFORE ranking
(ADR-001 Decision 5): a restricted policy cannot surface, however well it
matches. Without --role, the full corporate view is searched.
"""

import argparse
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from closeagent.embeddings import embed_texts

INDEX_DIR = Path("data/index")
TOP_K = 3


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("question")
    parser.add_argument("--role", default=None)
    args = parser.parse_args()

    chunks = json.loads((INDEX_DIR / "chunks.json").read_text(encoding="utf-8"))
    vectors = np.load(INDEX_DIR / "embeddings.npy")
    if args.role:
        visible = [i for i, c in enumerate(chunks) if args.role in c["roles"]]
        if not visible:
            raise SystemExit(f"no policies visible to role '{args.role}'")
        chunks = [chunks[i] for i in visible]
        vectors = vectors[visible]

    query = np.array(embed_texts([args.question])[0], dtype=np.float32)
    scores = vectors @ query / (np.linalg.norm(vectors, axis=1) * np.linalg.norm(query))
    for idx in np.argsort(scores)[::-1][:TOP_K]:
        chunk = chunks[int(idx)]
        print(f"\n--- {chunk['doc']} | {chunk['section']} | score {scores[idx]:.3f}")
        print(chunk["text"][:600])


if __name__ == "__main__":
    main()
