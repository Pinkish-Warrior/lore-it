"""Seed ChromaDB with KA articles from backend/kb/articles/.

One ChromaDB document per article (article_id as the document ID) — see
CLAUDE.md "Chunking strategy" (superseded 2026-09-19) for why section-level
chunking was scrapped for Phase 1.

Run with: python backend/kb/seed.py
"""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from rag.chroma_client import get_collection
from rag.embedder import embed

ARTICLES_DIR = Path(__file__).resolve().parent / "articles"

# Chroma metadata values must be str/int/float/bool — these fields are
# lists/dicts in the KA schema, so they're stored JSON-encoded and decoded
# again wherever an article is read back (see rag/pipeline.py).
JSON_ENCODED_FIELDS = {
    "symptoms",
    "environment",
    "resolution",
    "escalate_if",
    "capture_before_escalating",
    "tags",
}


def build_embedding_text(article: dict) -> str:
    resolution_steps = " | ".join(
        step for path in article["resolution"] for step in path["steps"]
    )
    return f"""
{article['title']}
Symptoms: {' | '.join(article['symptoms'])}
Root cause: {article['root_cause']}
Resolution: {resolution_steps}
Escalate if: {' | '.join(article['escalate_if'])}
""".strip()


def build_metadata(article: dict) -> dict:
    metadata = {}
    for key, value in article.items():
        if key in JSON_ENCODED_FIELDS:
            metadata[key] = json.dumps(value)
        else:
            metadata[key] = value
    return metadata


def main() -> None:
    collection = get_collection()

    article_paths = sorted(ARTICLES_DIR.glob("*.json"))
    if not article_paths:
        print(f"No articles found in {ARTICLES_DIR}")
        return

    ids, documents, metadatas = [], [], []
    for path in article_paths:
        article = json.loads(path.read_text())
        ids.append(article["article_id"])
        documents.append(build_embedding_text(article))
        metadatas.append(build_metadata(article))

    embeddings = embed(documents)

    collection.upsert(
        ids=ids,
        embeddings=embeddings,
        documents=documents,
        metadatas=metadatas,
    )

    print(f"Ingested {len(ids)} article(s) into '{collection.name}'.")


if __name__ == "__main__":
    main()
