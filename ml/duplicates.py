from itertools import combinations

from sklearn.feature_extraction.text import ENGLISH_STOP_WORDS, TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
from sklearn.metrics import precision_recall_fscore_support


def _pair_scores(records, vectorizer):
    texts = [record["text"] for record in records]
    vectors = vectorizer.transform(texts)
    scores = cosine_similarity(vectors)
    pairs = []
    for left, right in combinations(range(len(records)), 2):
        pairs.append(
            (
                records[left]["duplicate_group"] == records[right]["duplicate_group"],
                float(scores[left, right]),
            )
        )
    return pairs


def _metrics(pairs, threshold):
    truth = [int(duplicate) for duplicate, _ in pairs]
    predicted = [int(score >= threshold) for _, score in pairs]
    precision, recall, f1, _ = precision_recall_fscore_support(
        truth, predicted, average="binary", zero_division=0
    )
    return {
        "precision": float(precision),
        "recall": float(recall),
        "f1": float(f1),
    }


def _multilingual_pairs(records, pairs):
    indices = combinations(range(len(records)), 2)
    return [
        pair
        for (left, right), pair in zip(indices, pairs)
        if records[left].get("language") != "English"
        or records[right].get("language") != "English"
    ]


def _embedding_pair_scores(records):
    from ml.embeddings import encode_corpus

    vectors = encode_corpus(tuple(record["text"] for record in records))
    scores = cosine_similarity(vectors)
    return [
        (
            records[left]["duplicate_group"] == records[right]["duplicate_group"],
            float(scores[left, right]),
        )
        for left, right in combinations(range(len(records)), 2)
    ]


def evaluate_duplicate_detection(records, backend="tfidf"):
    training = [record for record in records if record["split"] == "train"]
    validation = [record for record in records if record["split"] == "validation"]
    test = [record for record in records if record["split"] == "test"]
    if not training or not validation or not test:
        raise ValueError("Train, validation, and test splits are all required.")

    non_informative = {
        "street",
        "residents",
        "report",
        "please",
        "investigate",
        "near",
        "homes",
        "road",
        "ward",
    }
    if backend == "sentence-transformers":
        validation_pairs = _embedding_pair_scores(validation)
        candidates = [step / 100 for step in range(10, 96, 2)]
    elif backend == "tfidf":
        vectorizer = TfidfVectorizer(
            lowercase=True,
            strip_accents="unicode",
            stop_words=sorted(set(ENGLISH_STOP_WORDS) | non_informative),
            ngram_range=(1, 2),
            sublinear_tf=True,
        )
        vectorizer.fit([record["text"] for record in training])
        validation_pairs = _pair_scores(validation, vectorizer)
        candidates = [step / 100 for step in range(10, 91, 5)]
    else:
        raise ValueError(f"Unknown duplicate backend: {backend}")
    threshold = max(
        candidates,
        key=lambda value: _metrics(validation_pairs, value)["f1"],
    )
    test_pairs = (
        _embedding_pair_scores(test)
        if backend == "sentence-transformers"
        else _pair_scores(test, vectorizer)
    )
    metrics = _metrics(test_pairs, threshold)
    multilingual_test_pairs = _multilingual_pairs(test, test_pairs)
    positive_pairs = sum(int(is_duplicate) for is_duplicate, _ in test_pairs)
    return {
        **metrics,
        "multilingual": _metrics(multilingual_test_pairs, threshold),
        "multilingual_test_pairs": len(multilingual_test_pairs),
        "threshold": threshold,
        "backend": backend,
        "test_pairs": len(test_pairs),
        "known_duplicate_pairs": positive_pairs,
    }
