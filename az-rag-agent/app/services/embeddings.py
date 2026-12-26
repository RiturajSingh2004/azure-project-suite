from __future__ import annotations

import hashlib
import os
import re
from abc import ABC, abstractmethod
from functools import lru_cache
from pathlib import Path

import numpy as np

TOKEN_RE = re.compile(r"[a-z0-9_.-]+")


class BaseEmbedder(ABC):
    dim: int

    @abstractmethod
    def embed_texts(self, texts: list[str]) -> list[list[float]]:
        raise NotImplementedError

    def embed_query(self, query: str) -> list[float]:
        return self.embed_texts([query])[0]


class HashEmbedder(BaseEmbedder):
    """Fast, zero-download deterministic 384-dim feature-hashing embedder for CI/unit tests."""

    def __init__(self, dim: int = 384) -> None:
        self.dim = dim

    def _encode_one(self, text: str) -> list[float]:
        vec = np.zeros(self.dim, dtype=np.float32)
        lowered = text.lower()
        tokens = TOKEN_RE.findall(lowered)
        # Word unigrams + character trigrams for robust lexical/morphological similarity
        features: list[tuple[str, float]] = [(f"w:{t}", 1.5) for t in tokens]
        for t in tokens:
            if len(t) >= 4:
                for i in range(len(t) - 2):
                    features.append((f"c:{t[i:i+3]}", 0.45))
        for i in range(len(tokens) - 1):
            features.append((f"b:{tokens[i]}_{tokens[i+1]}", 1.2))
        for feat, weight in features:
            digest = hashlib.blake2b(feat.encode("utf-8"), digest_size=8).digest()
            idx = int.from_bytes(digest[:4], "little") % self.dim
            sign = 1.0 if (digest[4] & 1) == 0 else -1.0
            vec[idx] += sign * weight
        norm = float(np.linalg.norm(vec))
        if norm > 0:
            vec /= norm
        return vec.tolist()

    def embed_texts(self, texts: list[str]) -> list[list[float]]:
        return [self._encode_one(t) for t in texts]


class BgeSmallEmbedder(BaseEmbedder):
    """Real 384-dim neural dense embeddings via fastembed ONNX (BAAI/bge-small-en-v1.5) cached on D:\\."""

    def __init__(self, cache_dir: str = "D:/azure-project-suite/.cache/fastembed") -> None:
        from fastembed import TextEmbedding

        self.dim = 384
        cache_path = Path(cache_dir)
        cache_path.mkdir(parents=True, exist_ok=True)
        os.environ.setdefault("FASTEMBED_CACHE_PATH", str(cache_path))
        self._model = TextEmbedding(model_name="BAAI/bge-small-en-v1.5", cache_dir=str(cache_path))

    def embed_texts(self, texts: list[str]) -> list[list[float]]:
        vectors = list(self._model.embed(texts))
        out: list[list[float]] = []
        for v in vectors:
            arr = np.asarray(v, dtype=np.float32)
            norm = float(np.linalg.norm(arr))
            if norm > 0:
                arr /= norm
            out.append(arr.tolist())
        return out

    def embed_query(self, query: str) -> list[float]:
        # BGE retrieval instruction prefix improves semantic paraphrase recall
        prefixed = f"Represent this sentence for searching relevant passages: {query}"
        return self.embed_texts([prefixed])[0]


@lru_cache(maxsize=4)
def get_embedder(kind: str = "hash", cache_dir: str = "D:/azure-project-suite/.cache/fastembed") -> BaseEmbedder:
    if kind == "bge_small":
        return BgeSmallEmbedder(cache_dir=cache_dir)
    return HashEmbedder(dim=384)
