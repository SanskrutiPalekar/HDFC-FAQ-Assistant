"""Embed chunks with a small local model (no API cost) and save a NumPy matrix.

The corpus is tiny (tens of chunks), so plain cosine similarity over a
normalised matrix is enough - no vector database needed.
"""
import numpy as np

from . import config


def build_index(chunks: list) -> np.ndarray | None:
    try:
        from fastembed import TextEmbedding
    except ImportError:
        print("  ! fastembed not installed - skipping embeddings (pip install fastembed).")
        return None
    model = TextEmbedding(model_name=config.EMBED_MODEL, cache_dir=str(config.MODEL_CACHE_DIR))
    vectors = np.array(list(model.embed([c["text"] for c in chunks])), dtype=np.float32)
    vectors /= np.linalg.norm(vectors, axis=1, keepdims=True)
    np.save(config.EMBEDDINGS_PATH, vectors)
    return vectors
