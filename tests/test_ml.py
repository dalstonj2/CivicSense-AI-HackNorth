import tempfile
import unittest
from pathlib import Path

from ml.classifier import detect_language, evaluate as evaluate_models
from ml.classifier import load_models, predict, train_models
from ml.dataset import build_records
from ml.duplicates import evaluate_duplicate_detection


class DatasetTests(unittest.TestCase):
    def test_dataset_has_held_out_group_disjoint_splits(self):
        records = build_records()
        self.assertGreaterEqual(len(records), 200)
        self.assertEqual(
            {record["split"] for record in records},
            {"train", "validation", "test"},
        )
        for split in ("train", "validation", "test"):
            self.assertEqual(
                {record["urgency"] for record in records if record["split"] == split},
                {"high", "medium", "low"},
            )
        splits_by_group = {}
        for record in records:
            splits_by_group.setdefault(record["duplicate_group"], set()).add(record["split"])
        self.assertTrue(all(len(splits) == 1 for splits in splits_by_group.values()))
        self.assertEqual({record["department"] for record in records}, {
            "water", "roads", "electricity", "sanitation", "health", "police"
        })
        self.assertEqual(
            {record["language"] for record in records},
            {"English", "Tamil", "Hindi", "Telugu"},
        )
        self.assertTrue(
            all(
                record["split"] == "test"
                for record in records
                if record["language"] != "English"
                and record["duplicate_group"].endswith("-01")
            )
        )

    def test_models_train_and_predict_known_labels(self):
        records = build_records()
        with tempfile.TemporaryDirectory() as directory:
            train_models(records, Path(directory))
            models = load_models(Path(directory))
            result = predict(models, "A live electrical wire is sparking beside the school.")
            evaluation = evaluate_models(models, records)

        self.assertEqual(result["department"], "electricity")
        self.assertEqual(result["urgency"], "high")
        self.assertGreaterEqual(result["department_confidence"], 0)
        self.assertLessEqual(result["department_confidence"], 1)
        self.assertEqual(evaluation["total"], 48)
        self.assertEqual(evaluation["multilingual_total"], 18)
        self.assertIsNotNone(evaluation["multilingual_department_accuracy"])

    def test_duplicate_threshold_uses_validation_split(self):
        report = evaluate_duplicate_detection(build_records())
        self.assertGreaterEqual(report["threshold"], 0.1)
        self.assertLessEqual(report["threshold"], 0.95)
        self.assertGreater(report["known_duplicate_pairs"], 0)
        self.assertGreater(report["test_pairs"], 0)
        self.assertGreater(report["multilingual_test_pairs"], 0)

    def test_detect_language_scripts(self):
        self.assertEqual(detect_language("Water pipeline leak on Gandhi Road."), "English")
        self.assertEqual(detect_language("குடிநீர் குழாய் உடைந்துள்ளது."), "Tamil")
        self.assertEqual(detect_language("पानी की पाइप लाइन लीक हो रही है।"), "Hindi")
        self.assertEqual(detect_language("తాగునీటి పైపు లీక్ అవుతోంది."), "Telugu")
        self.assertEqual(detect_language("Water pipe leak in குடிநீர் குழாய்"), "Mixed")

    def test_embeddings_fall_back_to_cpu_on_cuda_error(self):
        import sys
        from unittest.mock import patch
        from types import SimpleNamespace
        import numpy as np
        import ml.embeddings as embeddings

        class FakeEncoder:
            def __init__(self, device):
                self.device = device

            def encode(self, texts, **_kwargs):
                if self.device == "cuda":
                    raise RuntimeError("CUDA error: unknown error")
                return np.ones((len(texts), 4), dtype=np.float32)

        embeddings.get_encoder.cache_clear()
        embeddings.encode_corpus.cache_clear()
        embeddings._force_cpu = False
        try:
            with patch.object(embeddings, "REQUESTED_DEVICE", "auto"), patch.object(
                embeddings, "get_encoder", wraps=embeddings.get_encoder
            ):
                fake_torch = SimpleNamespace(
                    cuda=SimpleNamespace(is_available=lambda: True)
                )
                with patch.dict(sys.modules, {"torch": fake_torch}), patch.object(
                    embeddings, "_load_sentence_transformer", side_effect=FakeEncoder
                ):
                    vector = embeddings.encode_text("Water supply issue")
                    self.assertEqual(vector.shape, (4,))
                    self.assertTrue(embeddings._force_cpu)
        finally:
            embeddings._force_cpu = False
            embeddings.get_encoder.cache_clear()
            embeddings.encode_corpus.cache_clear()


if __name__ == "__main__":
    unittest.main()
