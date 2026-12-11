"""Local e5 encoding: build passage vectors once, then search any question.

Wraps pharmeazor.retrieve without changing it. Vector files stay in data/cache.
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

import numpy as np

from pharmeazor.retrieve.bm25 import load_passages
from pharmeazor.retrieve.embed import EmbeddingIndex

MODEL = "intfloat/multilingual-e5-small"
REVISION = "614241f622f53c4eeff9890bdc4f31cfecc418b3"
TAG = "multilingual-e5-small_local"
PASSAGE_PREFIX = "passage: "


def load_model():
    from sentence_transformers import SentenceTransformer

    return SentenceTransformer(MODEL, revision=REVISION, device="cpu")


def _files(cache: str | Path) -> tuple[Path, Path]:
    cache = Path(cache)
    return cache / f"passages_{TAG}.npy", cache / f"meta_{TAG}.json"


def _sha(path: str | Path) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def build_vectors(passages_path: str | Path, cache: str | Path, model) -> int:
    passages = load_passages(passages_path)
    vectors = model.encode(
        [PASSAGE_PREFIX + p["text"] for p in passages],
        batch_size=32,
        normalize_embeddings=True,
        show_progress_bar=True,
    )
    vector_file, meta_file = _files(cache)
    np.save(vector_file, np.asarray(vectors, dtype=np.float32))
    meta = {
        "model": MODEL,
        "revision": REVISION,
        "passages_sha256": _sha(passages_path),
        "passage_ids": [p["passage_id"] for p in passages],
    }
    meta_file.write_text(json.dumps(meta), encoding="utf-8")
    return len(passages)


def load_index(passages_path: str | Path, cache: str | Path, model) -> EmbeddingIndex:
    vector_file, meta_file = _files(cache)
    meta = json.loads(meta_file.read_text(encoding="utf-8"))
    passages = load_passages(passages_path)
    ids = [p["passage_id"] for p in passages]
    if meta["passages_sha256"] != _sha(passages_path) or meta["passage_ids"] != ids:
        raise ValueError("vectors were built from another passages file: rebuild them")
    if meta["revision"] != REVISION:
        raise ValueError("vectors were built with another model revision: rebuild them")

    def encode(text: str) -> np.ndarray:
        return model.encode([text], normalize_embeddings=True)[0]

    return EmbeddingIndex(passages, np.load(vector_file), {}, query_encoder=encode)
