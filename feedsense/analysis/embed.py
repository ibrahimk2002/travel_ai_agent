from __future__ import annotations

import os
from pathlib import Path
from typing import List, Optional

import faiss
import numpy as np
from sentence_transformers import SentenceTransformer


class EmbeddingService:
    def __init__(self, model: SentenceTransformer, index: faiss.IndexFlatIP, id_map: dict[int, int], storage_dir: Path):
        self.model = model
        self.index = index
        self.id_map = id_map
        self.storage_dir = storage_dir

    @classmethod
    async def create(cls, model_name: str) -> "EmbeddingService":
        storage_dir = Path(".vectors")
        storage_dir.mkdir(exist_ok=True)
        model = SentenceTransformer(model_name)
        dim = model.get_sentence_embedding_dimension()
        index = faiss.IndexFlatIP(dim)
        id_map: dict[int, int] = {}
        return cls(model, index, id_map, storage_dir)

    def embed(self, texts: List[str]) -> np.ndarray:
        vecs = self.model.encode(texts, convert_to_numpy=True, normalize_embeddings=True)
        return vecs.astype("float32")

    async def add_post_vectors(self, post_id: int, text: str) -> None:
        vec = self.embed([text])
        self.index.add(vec)
        self.id_map[post_id] = self.index.ntotal - 1

    async def similarity(self, a: np.ndarray, b: np.ndarray) -> float:
        a2 = a.reshape(1, -1).astype("float32")
        b2 = b.reshape(1, -1).astype("float32")
        return float(np.dot(a2, b2.T))

    async def persist(self) -> None:
        path = str(self.storage_dir / "faiss.index")
        faiss.write_index(self.index, path)

