import json

from anthropic import Anthropic

from config import settings
from rag.chroma_client import get_collection
from rag.embedder import embed_one
from rag.prompts import TROUBLESHOOT_PROMPT

TROUBLESHOOT_MODEL = "claude-haiku-4-5-20251001"
K = 4
SCORE_THRESHOLD = 0.4

_anthropic = Anthropic(api_key=settings.anthropic_api_key)


def _decode_metadata(metadata: dict) -> dict:
    decoded = dict(metadata)
    for key in ("symptoms", "environment", "resolution", "escalate_if", "capture_before_escalating", "tags"):
        if key in decoded and isinstance(decoded[key], str):
            decoded[key] = json.loads(decoded[key])
    return decoded


def retrieve(query: str, platform: str = "windows") -> list[dict]:
    collection = get_collection()
    query_embedding = embed_one(query)

    results = collection.query(
        query_embeddings=[query_embedding],
        n_results=K,
        where={"platform": platform},
    )

    if not results["ids"] or not results["ids"][0]:
        return []

    hits = []
    for doc_id, document, metadata, distance in zip(
        results["ids"][0],
        results["documents"][0],
        results["metadatas"][0],
        results["distances"][0],
    ):
        similarity = 1 - distance
        if similarity < SCORE_THRESHOLD:
            continue
        hits.append(
            {
                "article_id": doc_id,
                "document": document,
                "metadata": _decode_metadata(metadata),
                "score": similarity,
            }
        )
    return hits


def _format_context(hits: list[dict]) -> str:
    if not hits:
        return "(no matching articles found)"

    sections = []
    for hit in hits:
        meta = hit["metadata"]
        sections.append(
            f"""--- {meta['article_id']}: {meta['title']} ---
Symptoms: {' | '.join(meta['symptoms'])}
Root cause: {meta['root_cause']}
Resolution:
{chr(10).join(f"  [{p['path']}] " + "; ".join(p['steps']) for p in meta['resolution'])}
Escalate if: {' | '.join(meta['escalate_if'])}"""
        )
    return "\n\n".join(sections)


def answer_query(query: str, platform: str = "windows") -> dict:
    hits = retrieve(query, platform)
    context = _format_context(hits)

    prompt = TROUBLESHOOT_PROMPT.format(context=context, query=query)

    response = _anthropic.messages.create(
        model=TROUBLESHOOT_MODEL,
        max_tokens=1024,
        messages=[{"role": "user", "content": prompt}],
    )

    raw_text = response.content[0].text.strip()
    if raw_text.startswith("```"):
        raw_text = raw_text.split("```")[1]
        raw_text = raw_text.removeprefix("json").strip()
    parsed = json.loads(raw_text)

    parsed["sources"] = [
        {
            "article_id": hit["article_id"],
            "title": hit["metadata"]["title"],
            "score": round(hit["score"], 4),
            "verification_status": hit["metadata"]["verification_status"],
        }
        for hit in hits
    ]

    unverified = [s for s in parsed["sources"] if s["verification_status"] != "verified"]
    if unverified:
        ids = ", ".join(f"{s['article_id']} ({s['verification_status']})" for s in unverified)
        warning = f"Caution: this answer draws on article(s) not yet verified on a real Windows device — {ids}. Treat steps as a starting point, not confirmed guidance."
        parsed["note"] = f"{warning} {parsed['note']}" if parsed.get("note") else warning

    return parsed
