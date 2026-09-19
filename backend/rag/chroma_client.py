import json

import chromadb
from chromadb.api.models.Collection import Collection

from config import settings

_client = chromadb.PersistentClient(
    path=settings.chroma_path,
    settings=chromadb.Settings(anonymized_telemetry=False),
)

# Chroma metadata values must be str/int/float/bool — these KA article fields
# are lists/dicts, so seed.py JSON-encodes them and every reader decodes them
# back (see kb/seed.py JSON_ENCODED_FIELDS).
JSON_ENCODED_FIELDS = {
    "symptoms",
    "environment",
    "resolution",
    "escalate_if",
    "capture_before_escalating",
    "tags",
}


def get_collection() -> Collection:
    return _client.get_or_create_collection(
        name=settings.chroma_collection,
        metadata={"hnsw:space": "cosine"},
    )


def decode_metadata(metadata: dict) -> dict:
    decoded = dict(metadata)
    for key in JSON_ENCODED_FIELDS:
        if key in decoded and isinstance(decoded[key], str):
            decoded[key] = json.loads(decoded[key])
    return decoded
