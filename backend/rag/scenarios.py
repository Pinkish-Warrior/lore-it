from rag.chroma_client import decode_metadata, get_collection


def list_scenarios() -> list[dict]:
    collection = get_collection()
    results = collection.get()

    scenarios = []
    for metadata in results["metadatas"]:
        meta = decode_metadata(metadata)
        scenarios.append(
            {
                "id": meta["article_id"],
                "number": meta["number"],
                "title": meta["title"],
                "category": meta["category"],
                "tags": meta["tags"],
                "difficulty": meta["difficulty"],
            }
        )
    scenarios.sort(key=lambda s: s["number"])
    return scenarios


def get_scenario(article_id: str) -> dict | None:
    collection = get_collection()
    results = collection.get(ids=[article_id])

    if not results["metadatas"]:
        return None

    return decode_metadata(results["metadatas"][0])
