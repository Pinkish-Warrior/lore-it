import chromadb
from chromadb.api.models.Collection import Collection

from config import settings

_client = chromadb.PersistentClient(
    path=settings.chroma_path,
    settings=chromadb.Settings(anonymized_telemetry=False),
)


def get_collection() -> Collection:
    return _client.get_or_create_collection(
        name=settings.chroma_collection,
        metadata={"hnsw:space": "cosine"},
    )
