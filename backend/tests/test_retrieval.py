"""Regression test for RAG retrieval quality.

Stress-tests rag.pipeline.retrieve() against every KA article's own
`symptoms` text -- the closest thing to a labeled query set available
without real usage logs. See RAPPORT.md sections 6/6a for the manual
version of this check, the SCORE_THRESHOLD history, and why these
baseline numbers were chosen.
"""

import glob
import json
import os

import pytest

from rag.pipeline import retrieve

ARTICLES_DIR = os.path.join(os.path.dirname(__file__), "..", "kb", "articles")

# Baseline measured 2026-09-20 after the KA-WIN-008 / KA-WIN-020 wording
# fix. A drop in recall means a KB edit or threshold change silently broke
# retrieval for something that used to work.
MIN_RECALL = 1.0

# Noise (a wrong article admitted alongside the correct one) is an
# accepted, bounded tradeoff of SCORE_THRESHOLD = 0.35, not a bug on its
# own -- but a large jump means the threshold or RELATIVE_MARGIN moved
# without re-running this sweep to confirm the new tradeoff is still
# acceptable. Baseline 25.7% with RELATIVE_MARGIN = 0.15 (2026-09-22);
# was 51.5% before the margin existed.
MAX_NOISE_RATE = 0.35


def _load_query_cases():
    cases = []
    for path in sorted(glob.glob(os.path.join(ARTICLES_DIR, "*.json"))):
        with open(path) as f:
            article = json.load(f)
        for symptom in article["symptoms"]:
            cases.append((article["article_id"], symptom))
    return cases


@pytest.fixture(scope="session")
def retrieval_results():
    """Runs every KB article's own symptoms through the real retrieve()
    pipeline once, so both tests below can assert on it without repeating
    ~100 embedding + ChromaDB calls."""
    results = []
    for article_id, symptom in _load_query_cases():
        hits = retrieve(symptom, platform="windows")
        hit_ids = [hit["article_id"] for hit in hits]
        results.append(
            {
                "article_id": article_id,
                "symptom": symptom,
                "hit_ids": hit_ids,
                "correct": article_id in hit_ids,
                "noisy": any(hid != article_id for hid in hit_ids),
            }
        )
    return results


def test_recall_on_kb_symptoms(retrieval_results):
    missed = [r for r in retrieval_results if not r["correct"]]
    recall = 1 - (len(missed) / len(retrieval_results))

    assert recall >= MIN_RECALL, (
        f"Recall dropped to {recall:.1%} (expected >= {MIN_RECALL:.1%}). "
        f"Missed {len(missed)}/{len(retrieval_results)}:\n"
        + "\n".join(
            f"  [{r['article_id']}] {r['symptom']!r} -> got {r['hit_ids'] or 'no hits'}"
            for r in missed
        )
    )


def test_noise_rate_on_kb_symptoms(retrieval_results):
    noisy = [r for r in retrieval_results if r["noisy"]]
    noise_rate = len(noisy) / len(retrieval_results)

    assert noise_rate <= MAX_NOISE_RATE, (
        f"Noise rate jumped to {noise_rate:.1%} (expected <= {MAX_NOISE_RATE:.1%}). "
        f"See RAPPORT.md section 6 for the accepted baseline and why."
    )
