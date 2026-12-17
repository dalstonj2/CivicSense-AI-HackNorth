import os
from functools import lru_cache

import numpy as np

MODEL_NAME = os.getenv(
    "CIVICSENSE_EMBEDDING_MODEL",
    "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2",
)
REQUESTED_DEVICE = os.getenv("CIVICSENSE_EMBEDDING_DEVICE", "auto")


@lru_cache(maxsize=1)
def get_encoder():
    try:
        import torch
        from sentence_transformers import SentenceTransformer
    except ImportError as error:
        raise RuntimeError(
            "Multilingual embedding dependencies are missing. Install requirements-embeddings-gpu.txt."
        ) from error

    if REQUESTED_DEVICE == "cuda" and not torch.cuda.is_available():
        raise RuntimeError("CUDA embedding mode requested, but PyTorch cannot access a CUDA GPU.")
    device = (
        "cuda" if REQUESTED_DEVICE == "cuda"
        else "cpu" if REQUESTED_DEVICE == "cpu"
        else "cuda" if torch.cuda.is_available()
        else "cpu"
    )
    try:
        return SentenceTransformer(MODEL_NAME, device=device, local_files_only=True), device
    except Exception:
        return SentenceTransformer(MODEL_NAME, device=device), device


def encode_text(text):
    """Encode a single text into a normalized float32 embedding vector."""
    encoder, _ = get_encoder()
    vector = encoder.encode(
        [text],
        convert_to_numpy=True,
        normalize_embeddings=True,
        show_progress_bar=False,
    )[0]
    return np.asarray(vector, dtype=np.float32)


@lru_cache(maxsize=4)
def encode_corpus(texts):
    encoder, _ = get_encoder()
    vectors = encoder.encode(
        list(texts),
        batch_size=16,
        convert_to_numpy=True,
        normalize_embeddings=True,
        show_progress_bar=False,
    )
    return np.asarray(vectors, dtype=np.float32)


def similarity_scores(query, candidates):
    if not candidates:
        return np.asarray([], dtype=np.float32)
    query_vector = encode_text(query)
    corpus_vectors = encode_corpus(tuple(candidates))
    return corpus_vectors @ query_vector


def similarity_against_vectors(query, candidate_vectors):
    """Compute cosine similarity between a query string and precomputed unit vectors."""
    if len(candidate_vectors) == 0:
        return np.asarray([], dtype=np.float32)
    query_vector = encode_text(query)
    matrix = np.asarray(candidate_vectors, dtype=np.float32)
    return matrix @ query_vector


def backend_description():
    _, device = get_encoder()
    return f"sentence-transformers:{MODEL_NAME}:{device}"
