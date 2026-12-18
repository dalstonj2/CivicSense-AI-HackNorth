import os
from functools import lru_cache

import numpy as np

MODEL_NAME = os.getenv(
    "CIVICSENSE_EMBEDDING_MODEL",
    "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2",
)
REQUESTED_DEVICE = os.getenv("CIVICSENSE_EMBEDDING_DEVICE", "auto")
_force_cpu = False


def _load_sentence_transformer(device):
    from sentence_transformers import SentenceTransformer

    try:
        return SentenceTransformer(MODEL_NAME, device=device, local_files_only=True)
    except Exception:
        return SentenceTransformer(MODEL_NAME, device=device)


@lru_cache(maxsize=1)
def get_encoder():
    global _force_cpu
    try:
        import torch
    except ImportError as error:
        raise RuntimeError(
            "Multilingual embedding dependencies are missing. Install requirements-embeddings-gpu.txt."
        ) from error

    if REQUESTED_DEVICE == "cuda" and not torch.cuda.is_available():
        raise RuntimeError("CUDA embedding mode requested, but PyTorch cannot access a CUDA GPU.")
    device = (
        "cuda" if REQUESTED_DEVICE == "cuda"
        else "cpu" if (REQUESTED_DEVICE == "cpu" or _force_cpu)
        else "cuda" if torch.cuda.is_available()
        else "cpu"
    )
    try:
        return _load_sentence_transformer(device), device
    except RuntimeError as error:
        if device == "cuda" and REQUESTED_DEVICE == "auto" and "cuda" in str(error).lower():
            _force_cpu = True
            return _load_sentence_transformer("cpu"), "cpu"
        raise


def _encode_list(texts, batch_size=16):
    global _force_cpu
    encoder, device = get_encoder()
    try:
        vectors = encoder.encode(
            list(texts),
            batch_size=batch_size,
            convert_to_numpy=True,
            normalize_embeddings=True,
            show_progress_bar=False,
        )
    except RuntimeError as error:
        if device == "cuda" and REQUESTED_DEVICE == "auto" and "cuda" in str(error).lower():
            _force_cpu = True
            get_encoder.cache_clear()
            encode_corpus.cache_clear()
            encoder, _ = get_encoder()
            vectors = encoder.encode(
                list(texts),
                batch_size=batch_size,
                convert_to_numpy=True,
                normalize_embeddings=True,
                show_progress_bar=False,
            )
        else:
            raise
    return np.asarray(vectors, dtype=np.float32)


def encode_text(text):
    """Encode a single text into a normalized float32 embedding vector."""
    return _encode_list([text], batch_size=1)[0]


@lru_cache(maxsize=4)
def encode_corpus(texts):
    return _encode_list(texts, batch_size=16)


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
