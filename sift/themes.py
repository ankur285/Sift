"""Step 3: cluster feedback units into themes and have Claude name them in a 2-level taxonomy."""

import random
from collections import defaultdict

import anthropic
import numpy as np

from sift.llm import LLMError, call_json

SYSTEM_PROMPT = """You build a feedback taxonomy for a product team.

You get clusters of customer feedback summaries from app reviews. For each cluster:
- name: a short, specific theme name (2-6 words) a PM would put on a roadmap, e.g. "Bill payment not reflecting"
- description: one sentence on what customers are saying
- parent: a broader category grouping related themes

Use {parents} distinct parents across all clusters and reuse the exact same parent string for related themes.
Avoid vague names like "General feedback" unless the cluster really is generic praise or complaints.
Return exactly one entry per cluster_id you were given."""



def system_prompt(num_clusters: int) -> str:
    """A few themes need fewer parent categories, or every theme ends up in its own category."""
    return SYSTEM_PROMPT.format(parents="4-7" if num_clusters > 10 else "2-4")


SCHEMA = {
    "type": "object",
    "properties": {
        "themes": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "cluster_id": {"type": "integer"},
                    "name": {"type": "string"},
                    "description": {"type": "string"},
                    "parent": {"type": "string"},
                },
                "required": ["cluster_id", "name", "description", "parent"],
                "additionalProperties": False,
            },
        }
    },
    "required": ["themes"],
    "additionalProperties": False,
}


def cluster_units(embeddings: np.ndarray, num_clusters: int) -> np.ndarray:
    """K-means: predictable and easy to explain. Fixed seed so reruns give the same themes."""
    # Imported here: scikit-learn costs ~80 MB of memory, and the web API only needs it for uploads.
    from sklearn.cluster import KMeans

    k = min(num_clusters, len(embeddings))
    return KMeans(n_clusters=k, n_init=10, random_state=42).fit_predict(embeddings)


def build_cluster_prompt(units: list[dict], labels: np.ndarray, samples_per_cluster: int) -> str:
    by_cluster: dict[int, list[dict]] = defaultdict(list)
    for unit, label in zip(units, labels):
        by_cluster[int(label)].append(unit)

    rng = random.Random(42)
    blocks = []
    for cluster_id in sorted(by_cluster):
        members = by_cluster[cluster_id]
        sample = rng.sample(members, min(samples_per_cluster, len(members)))
        lines = "\n".join(f"- [{u['type']}, {u['sentiment']}] {u['summary']}" for u in sample)
        blocks.append(f'<cluster id="{cluster_id}" size="{len(members)}">\n{lines}\n</cluster>')
    return "\n\n".join(blocks)


def validate_themes(payload: dict, cluster_ids: set[int]) -> dict[int, dict]:
    """Make sure every cluster got exactly one name. Raises LLMError otherwise."""
    named = {t["cluster_id"]: t for t in payload["themes"] if t["cluster_id"] in cluster_ids}
    missing = cluster_ids - named.keys()
    if missing:
        raise LLMError(f"model did not name clusters {sorted(missing)}")
    return named


def name_clusters(
    client: anthropic.Anthropic,
    units: list[dict],
    labels: np.ndarray,
    *,
    model: str,
    samples_per_cluster: int,
) -> list[dict]:
    payload = call_json(
        client,
        model=model,
        system=system_prompt(len(set(labels.tolist()))),
        user=build_cluster_prompt(units, labels, samples_per_cluster),
        schema=SCHEMA,
        effort="high",  # one call that shapes the whole dashboard; worth the extra thinking
        max_tokens=16000,
    )
    named = validate_themes(payload, {int(label) for label in labels})
    return [
        {
            "theme_id": cluster_id,
            "name": t["name"].strip(),
            "description": t["description"].strip(),
            "parent": t["parent"].strip(),
        }
        for cluster_id, t in sorted(named.items())
    ]
