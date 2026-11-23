"""Text embeddings via fastembed (small local ONNX model: free, no extra API key, no PyTorch)."""

from functools import lru_cache

import numpy as np
from fastembed import TextEmbedding


@lru_cache(maxsize=1)
def get_model(name: str) -> TextEmbedding:
    return TextEmbedding(name)


def _normalize(vectors: np.ndarray) -> np.ndarray:
    norms = np.linalg.norm(vectors, axis=1, keepdims=True)
    return vectors / np.clip(norms, 1e-12, None)


def embed_passages(texts: list[str], model_name: str) -> np.ndarray:
    return _normalize(np.array(list(get_model(model_name).passage_embed(texts)), dtype=np.float32))


def embed_query(text: str, model_name: str) -> np.ndarray:
    return _normalize(np.array(list(get_model(model_name).query_embed(text)), dtype=np.float32))[0]
