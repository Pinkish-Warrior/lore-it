from sentence_transformers import SentenceTransformer

_model = SentenceTransformer("all-MiniLM-L6-v2")


def embed(texts: list[str]) -> list[list[float]]:
    return _model.encode(texts).tolist()


def embed_one(text: str) -> list[float]:
    return _model.encode([text])[0].tolist()
