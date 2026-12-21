import json
import logging

from anthropic import Anthropic

from config import settings
from rag.chroma_client import decode_metadata, get_collection
from rag.embedder import embed_one
from rag.prompts import ESCALATE_PROMPT, TRANSLATE_PROMPT, TROUBLESHOOT_PROMPT
from rag.schemas import ENUM_FIELDS, ESCALATE_SCHEMA, TRANSLATE_SCHEMA, TROUBLESHOOT_SCHEMA

TROUBLESHOOT_MODEL = "claude-haiku-4-5-20251001"
ESCALATE_MODEL = "claude-sonnet-5"
TRANSLATE_MODEL = "claude-haiku-4-5-20251001"
# Covers thinking and the answer together. Sonnet 5 thinks by default (its
# thinking is hidden), and at 1024 longer tickets ran out mid-JSON, which made
# about half of Escalate's calls fail.
MAX_TOKENS = 4096
K = 4
SCORE_THRESHOLD = 0.35
# Secondary hits must also score within this of the best hit — drops weak
# articles that only clear SCORE_THRESHOLD alongside a strong match.
# 0.15 halved noise (51.5% -> 25.7%) at 100% recall; see RAPPORT.md §13.
RELATIVE_MARGIN = 0.15

_anthropic = Anthropic(api_key=settings.anthropic_api_key)

# One JSON line per query the KB couldn't answer well — the list of articles
# to write next. Visible in Railway's logs; filter on "kb_gap".
_gap_log = logging.getLogger("lore.kb_gap")


class ClaudeOutputError(RuntimeError):
    """Claude's reply was cut off or refused, so it isn't a complete answer."""


def _call_claude_json(model: str, prompt: str, schema: dict) -> dict:
    response = _anthropic.messages.create(
        model=model,
        max_tokens=MAX_TOKENS,
        messages=[{"role": "user", "content": prompt}],
        # Structured outputs: the API returns JSON matching `schema`. Sent via
        # extra_body because the pinned SDK predates the output_config parameter.
        extra_body={"output_config": {"format": {"type": "json_schema", "schema": schema}}},
    )

    if response.stop_reason != "end_turn":
        raise ClaudeOutputError(
            f"{model} stopped with stop_reason={response.stop_reason!r} "
            f"after {response.usage.output_tokens} output tokens (max_tokens={MAX_TOKENS})"
        )

    # Thinking blocks come back with no text (display "omitted"), so join only
    # the real text parts.
    raw_text = "".join(block.text for block in response.content if getattr(block, "text", None)).strip()
    if raw_text.startswith("```"):  # defensive: shouldn't happen with a schema
        raw_text = raw_text.split("```")[1]
        raw_text = raw_text.removeprefix("json").strip()
    parsed = json.loads(raw_text)

    # The docs warn enum values can come back in a different case.
    for field in ENUM_FIELDS:
        if isinstance(parsed.get(field), str):
            parsed[field] = parsed[field].lower()
    return parsed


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
                "metadata": decode_metadata(metadata),
                "score": similarity,
            }
        )

    # Chroma returns hits sorted by distance, so hits[0] is the best match.
    if hits:
        hits = [hit for hit in hits if hit["score"] >= hits[0]["score"] - RELATIVE_MARGIN]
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
    parsed = _call_claude_json(TROUBLESHOOT_MODEL, prompt, TROUBLESHOOT_SCHEMA)

    parsed["sources"] = [
        {
            "article_id": hit["article_id"],
            "title": hit["metadata"]["title"],
            "score": round(hit["score"], 4),
            "verification_status": hit["metadata"]["verification_status"],
        }
        for hit in hits
    ]

    if parsed.get("confidence") == "low" or not hits:
        _gap_log.warning(
            "kb_gap %s",
            json.dumps(
                {
                    "query": query,
                    "platform": platform,
                    "confidence": parsed.get("confidence"),
                    "top_article": hits[0]["article_id"] if hits else None,
                    "top_score": round(hits[0]["score"], 4) if hits else None,
                }
            ),
        )

    # A no-match answer (no steps) didn't draw on any article, so the
    # unverified-article caution would be misleading there.
    unverified = [s for s in parsed["sources"] if s["verification_status"] != "verified"]
    if unverified and parsed.get("steps"):
        ids = ", ".join(f"{s['article_id']} ({s['verification_status']})" for s in unverified)
        warning = f"Caution: this answer draws on article(s) not yet verified on a real Windows device — {ids}. Treat steps as a starting point, not confirmed guidance."
        parsed["note"] = f"{warning} {parsed['note']}" if parsed.get("note") else warning

    return parsed


def escalate_ticket(description: str, steps_tried: list[str]) -> dict:
    steps_text = "\n".join(f"- {step}" for step in steps_tried) if steps_tried else "(none)"
    prompt = ESCALATE_PROMPT.format(description=description, steps_tried=steps_text)
    return _call_claude_json(ESCALATE_MODEL, prompt, ESCALATE_SCHEMA)


def translate_text(technical_text: str, tone: str) -> dict:
    prompt = TRANSLATE_PROMPT.format(technical_text=technical_text, tone=tone)
    return _call_claude_json(TRANSLATE_MODEL, prompt, TRANSLATE_SCHEMA)
