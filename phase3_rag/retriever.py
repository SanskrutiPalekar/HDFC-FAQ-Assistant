"""Local semantic retrieval using saved embeddings and BAAI/bge-small-en-v1.5."""
import json
import numpy as np
from phase1_ingestion import config as p1
from . import config

class Retriever:
    def __init__(self):
        self.chunks = json.loads(p1.CHUNKS_PATH.read_text(encoding="utf-8"))
        self.embeddings = np.load(p1.EMBEDDINGS_PATH)
        self._model = None

    def _get_model(self):
        if self._model is None:
            from fastembed import TextEmbedding
            self._model = TextEmbedding(
                model_name=p1.EMBED_MODEL,
                cache_dir=str(p1.MODEL_CACHE_DIR)
            )
        return self._model

    def retrieve(self, query: str, top_k: int = config.TOP_K) -> list[dict]:
        """Returns top_k matching chunks with similarity scores."""
        model = self._get_model()
        q_vec = np.array(list(model.query_embed([query]))[0], dtype=np.float32)
        norm = np.linalg.norm(q_vec)
        if norm > 0:
            q_vec /= norm

        scores = self.embeddings @ q_vec
        ranked_indices = np.argsort(scores)[::-1][:top_k]

        results = []
        for idx in ranked_indices:
            chunk = dict(self.chunks[idx])
            chunk["score"] = float(scores[idx])
            results.append(chunk)
        return results
