import csv
import json
import os
from collections import defaultdict
from importlib.util import find_spec
from pathlib import Path

import joblib
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, precision_recall_fscore_support
from sklearn.pipeline import FeatureUnion, make_pipeline

ROOT = Path(__file__).resolve().parents[1]
DATA_PATH = ROOT / "data" / "synthetic_petitions.csv"
MODEL_DIR = ROOT / "models"
DEPARTMENT_MODEL_PATH = MODEL_DIR / "department.joblib"
URGENCY_MODEL_PATH = MODEL_DIR / "urgency.joblib"

SCRIPT_RANGES = (
    ("Tamil", 0x0B80, 0x0BFF),
    ("Hindi", 0x0900, 0x097F),
    ("Telugu", 0x0C00, 0x0C7F),
)


def detect_language(text):
    """Detect petition language from Unicode script blocks with zero external dependencies."""
    scripts = set()
    has_latin = False
    for ch in text:
        code = ord(ch)
        if ("A" <= ch <= "Z") or ("a" <= ch <= "z"):
            has_latin = True
            continue
        for name, start, end in SCRIPT_RANGES:
            if start <= code <= end:
                scripts.add(name)
                break
    if len(scripts) > 1 or (scripts and has_latin):
        return "Mixed"
    if len(scripts) == 1:
        return next(iter(scripts))
    return "English"


def load_records(path=DATA_PATH):
    with Path(path).open(newline="", encoding="utf-8") as file:
        return list(csv.DictReader(file))


def build_pipeline():
    return make_pipeline(
        FeatureUnion(
            [
                (
                    "word",
                    TfidfVectorizer(
                        lowercase=True,
                        strip_accents="unicode",
                        ngram_range=(1, 2),
                        sublinear_tf=True,
                    ),
                ),
                (
                    "character",
                    TfidfVectorizer(
                        analyzer="char_wb",
                        ngram_range=(3, 5),
                        min_df=2,
                        sublinear_tf=True,
                    ),
                ),
            ]
        ),
        LogisticRegression(
            C=2.5,
            max_iter=1000,
            class_weight="balanced",
            random_state=42,
        ),
    )


def train_models(records=None, output_dir=MODEL_DIR):
    records = records if records is not None else load_records()
    training = [record for record in records if record["split"] == "train"]
    if not training:
        raise ValueError("The training split is empty.")

    departments = build_pipeline()
    urgencies = build_pipeline()
    texts = [record["text"] for record in training]
    y_department = [record["department"] for record in training]
    y_urgency = [record["urgency"] for record in training]
    departments.fit(texts, y_department)
    urgencies.fit(texts, y_urgency)
    from ml.duplicates import evaluate_duplicate_detection

    duplicate_backend = os.getenv("CIVICSENSE_EMBEDDING_BACKEND", "tfidf")
    duplicate_report = evaluate_duplicate_detection(records, duplicate_backend)

    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    joblib.dump(departments, output_dir / "department.joblib")
    joblib.dump(urgencies, output_dir / "urgency.joblib")

    multilingual_trained = False
    if (
        duplicate_backend == "sentence-transformers"
        or os.getenv("CIVICSENSE_MULTILINGUAL_CLASSIFIER") == "1"
    ) and find_spec("sentence_transformers"):
        from ml.embeddings import encode_corpus

        embeddings = encode_corpus(tuple(texts))
        multi_departments = LogisticRegression(
            C=4.0,
            max_iter=1000,
            class_weight="balanced",
            random_state=42,
        )
        multi_urgencies = LogisticRegression(
            C=4.0,
            max_iter=1000,
            class_weight="balanced",
            random_state=42,
        )
        multi_departments.fit(embeddings, y_department)
        multi_urgencies.fit(embeddings, y_urgency)
        joblib.dump(multi_departments, output_dir / "multilingual_department.joblib")
        joblib.dump(multi_urgencies, output_dir / "multilingual_urgency.joblib")
        multilingual_trained = True

    metadata = {
        "classifier": "Word + character TF-IDF and Logistic Regression",
        "multilingual_classifier": (
            "Multilingual MiniLM embeddings + Logistic Regression"
            if multilingual_trained
            else "none"
        ),
        "training_records": len(training),
        "departments": sorted(set(y_department)),
        "urgency_labels": sorted(set(y_urgency)),
        "dataset": "grouped synthetic English-first with multilingual held-out samples",
        "version": "1.2",
        "duplicate_method": duplicate_backend,
        "duplicate_backend": duplicate_backend,
        "duplicate_threshold": duplicate_report["threshold"],
    }
    (output_dir / "metadata.json").write_text(
        json.dumps(metadata, indent=2), encoding="utf-8"
    )
    return departments, urgencies, metadata


def load_models(model_dir=MODEL_DIR):
    model_dir = Path(model_dir)
    department_path = model_dir / "department.joblib"
    urgency_path = model_dir / "urgency.joblib"
    if not department_path.is_file() or not urgency_path.is_file():
        return None
    loaded = {
        "department": joblib.load(department_path),
        "urgency": joblib.load(urgency_path),
    }
    multi_dept_path = model_dir / "multilingual_department.joblib"
    multi_urg_path = model_dir / "multilingual_urgency.joblib"
    if multi_dept_path.is_file() and multi_urg_path.is_file():
        loaded["multilingual_department"] = joblib.load(multi_dept_path)
        loaded["multilingual_urgency"] = joblib.load(multi_urg_path)
    return loaded


def predict(models, text):
    language = detect_language(text)
    if (
        language != "English"
        and "multilingual_department" in models
        and "multilingual_urgency" in models
        and find_spec("sentence_transformers")
    ):
        from ml.embeddings import encode_text

        vector = encode_text(text).reshape(1, -1)
        department_model = models["multilingual_department"]
        urgency_model = models["multilingual_urgency"]
        department = department_model.predict(vector)[0]
        urgency = urgency_model.predict(vector)[0]
        department_probabilities = department_model.predict_proba(vector)[0]
        urgency_probabilities = urgency_model.predict_proba(vector)[0]
        return {
            "department": department,
            "urgency": urgency,
            "department_confidence": float(max(department_probabilities)),
            "urgency_confidence": float(max(urgency_probabilities)),
            "model_variant": "multilingual-embeddings",
        }

    department_model = models["department"]
    urgency_model = models["urgency"]
    department = department_model.predict([text])[0]
    urgency = urgency_model.predict([text])[0]
    department_probabilities = department_model.predict_proba([text])[0]
    urgency_probabilities = urgency_model.predict_proba([text])[0]
    return {
        "department": department,
        "urgency": urgency,
        "department_confidence": float(max(department_probabilities)),
        "urgency_confidence": float(max(urgency_probabilities)),
        "model_variant": "tfidf-logistic-regression",
    }


def evaluate(models, records):
    held_out = [record for record in records if record["split"] == "test"]
    test = [record for record in held_out if record.get("language") == "English"]
    multilingual = [record for record in held_out if record.get("language") != "English"]
    if not test:
        raise ValueError("The held-out English test split is empty.")
    texts = [record["text"] for record in test]
    expected_departments = [record["department"] for record in test]
    expected_urgencies = [record["urgency"] for record in test]
    predicted_departments = models["department"].predict(texts).tolist()
    predicted_urgencies = models["urgency"].predict(texts).tolist()
    precision, recall, f1, _ = precision_recall_fscore_support(
        expected_departments,
        predicted_departments,
        average="macro",
        zero_division=0,
    )
    urgency_precision, urgency_recall, urgency_f1, _ = precision_recall_fscore_support(
        expected_urgencies,
        predicted_urgencies,
        average="macro",
        zero_division=0,
    )
    failures = []
    department_stats = defaultdict(lambda: {"department": "", "total": 0, "correct": 0})
    for record, department, urgency in zip(test, predicted_departments, predicted_urgencies):
        stats = department_stats[record["department"]]
        stats["department"] = record["department"]
        stats["total"] += 1
        if department == record["department"]:
            stats["correct"] += 1
        if department != record["department"] or urgency != record["urgency"]:
            failures.append(
                {
                    "id": record["id"],
                    "text": record["text"],
                    "expected_department": record["department"],
                    "predicted_department": department,
                    "expected_urgency": record["urgency"],
                    "predicted_urgency": urgency,
                }
            )
    multilingual_department_accuracy = None
    multilingual_urgency_accuracy = None
    if multilingual:
        multilingual_texts = [record["text"] for record in multilingual]
        if (
            "multilingual_department" in models
            and "multilingual_urgency" in models
            and find_spec("sentence_transformers")
        ):
            from ml.embeddings import encode_corpus

            multilingual_vectors = encode_corpus(tuple(multilingual_texts))
            multilingual_department_predictions = models["multilingual_department"].predict(
                multilingual_vectors
            ).tolist()
            multilingual_urgency_predictions = models["multilingual_urgency"].predict(
                multilingual_vectors
            ).tolist()
        else:
            multilingual_department_predictions = models["department"].predict(
                multilingual_texts
            ).tolist()
            multilingual_urgency_predictions = models["urgency"].predict(
                multilingual_texts
            ).tolist()
        multilingual_department_accuracy = accuracy_score(
            [record["department"] for record in multilingual],
            multilingual_department_predictions,
        )
        multilingual_urgency_accuracy = accuracy_score(
            [record["urgency"] for record in multilingual],
            multilingual_urgency_predictions,
        )
    return {
        "total": len(test),
        "multilingual_total": len(multilingual),
        "multilingual_department_accuracy": (
            float(multilingual_department_accuracy)
            if multilingual_department_accuracy is not None
            else None
        ),
        "multilingual_urgency_accuracy": (
            float(multilingual_urgency_accuracy)
            if multilingual_urgency_accuracy is not None
            else None
        ),
        "department_accuracy": accuracy_score(expected_departments, predicted_departments),
        "department_precision_macro": float(precision),
        "department_recall_macro": float(recall),
        "department_f1_macro": float(f1),
        "urgency_accuracy": accuracy_score(expected_urgencies, predicted_urgencies),
        "urgency_precision_macro": float(urgency_precision),
        "urgency_recall_macro": float(urgency_recall),
        "urgency_f1_macro": float(urgency_f1),
        "department_rows": [
            {
                **row,
                "accuracy": row["correct"] / row["total"] if row["total"] else 0,
            }
            for row in department_stats.values()
        ],
        "failures": failures,
    }


if __name__ == "__main__":
    fitted_models = train_models()
    records = load_records()
    report = evaluate(load_models(MODEL_DIR), records)
    (MODEL_DIR / "baseline-evaluation.json").write_text(
        json.dumps(report, indent=2), encoding="utf-8"
    )
    print(json.dumps({
        "metadata": fitted_models[2],
        "baseline_department_accuracy": report["department_accuracy"],
        "baseline_department_macro_f1": report["department_f1_macro"],
        "baseline_urgency_accuracy": report["urgency_accuracy"],
        "baseline_urgency_macro_f1": report["urgency_f1_macro"],
        "multilingual_department_accuracy": report["multilingual_department_accuracy"],
        "multilingual_urgency_accuracy": report["multilingual_urgency_accuracy"],
        "held_out_records": report["total"],
        "error_cases": len(report["failures"]),
    }, indent=2))
