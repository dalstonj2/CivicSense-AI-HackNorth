import unittest
import tempfile
from pathlib import Path

from fastapi.testclient import TestClient

import app


class ApplicationTests(unittest.TestCase):
    def test_domain_rules_resolve_ambiguous_routes(self):
        self.assertEqual(
            app.predict_decision("Sewage is entering the drinking water supply.")[ "department"],
            "water",
        )
        self.assertEqual(
            app.predict_decision("A repeat theft is occurring near Gandhi Road.")[ "department"],
            "police",
        )

    def test_urgent_hazard_is_promoted_to_high(self):
        decision = app.predict_decision("A live wire is sparking outside the school.")
        self.assertEqual(decision["urgency"], "high")
        self.assertIn("safety", decision["urgency_reason"])

    def test_chat_can_lookup_a_saved_complaint(self):
        client = TestClient(app.app)
        response = client.post(
            "/api/chat",
            json={"message": "What is the status of CS-0001?"},
        )
        self.assertEqual(response.status_code, 200)
        self.assertIn("CS-0001", response.json()["answer"])
        self.assertEqual(response.json()["mode"], "local-data")

    def test_new_petition_persists_classifier_source(self):
        original_db_path = app.DB_PATH
        with tempfile.TemporaryDirectory() as directory:
            app.DB_PATH = Path(directory) / "test.sqlite"
            try:
                app.init_db()
                with TestClient(app.app) as client:
                    response = client.post(
                        "/api/petitions",
                        json={
                            "text": "The community drain is blocked and waste is overflowing.",
                            "summary": "Blocked community drain.",
                            "department": "sanitation",
                            "urgency": "high",
                            "urgency_reason": "Overflow is reported.",
                            "detected_language": "English",
                            "ward": "W-104",
                            "source": "text",
                            "classifier_source": "test-classifier",
                        },
                    )
                    self.assertEqual(response.status_code, 200)
                    petition_id = response.json()["record"]["id"]
                    details = client.get(f"/api/petitions/{petition_id}").json()["petition"]
                    self.assertEqual(details["classifier_source"], "test-classifier")
            finally:
                app.DB_PATH = original_db_path

    def test_triage_offline_language_detection_and_tfidf_duplicates(self):
        original_db_path = app.DB_PATH
        original_backend = app.DUPLICATE_BACKEND
        original_threshold = app.DUPLICATE_THRESHOLD
        with tempfile.TemporaryDirectory() as directory:
            app.DB_PATH = Path(directory) / "test.sqlite"
            app.DUPLICATE_BACKEND = "tfidf"
            app.DUPLICATE_THRESHOLD = 0.25
            try:
                app.init_db()
                with TestClient(app.app) as client:
                    english = client.post(
                        "/api/triage",
                        json={
                            "text": "The drinking water pipeline on Gandhi Road has been leaking for 3 days.",
                            "ward": "W-104",
                        },
                    )
                    self.assertEqual(english.status_code, 200)
                    payload = english.json()
                    self.assertEqual(payload["analysis"]["department"], "water")
                    self.assertEqual(payload["analysis"]["detected_language"], "English")
                    self.assertGreaterEqual(len(payload["duplicates"]), 1)

                    tamil = client.post(
                        "/api/triage",
                        json={
                            "text": "குடிநீர் குழாயில் கழிவுநீர் கலப்பதால் தண்ணீர் மாசடைந்துள்ளது.",
                            "ward": "W-104",
                        },
                    )
                    self.assertEqual(tamil.status_code, 200)
                    self.assertEqual(tamil.json()["analysis"]["detected_language"], "Tamil")
            finally:
                app.DB_PATH = original_db_path
                app.DUPLICATE_BACKEND = original_backend
                app.DUPLICATE_THRESHOLD = original_threshold

    def test_validation_filtering_status_patch_and_duplicate_of(self):
        original_db_path = app.DB_PATH
        original_backend = app.DUPLICATE_BACKEND
        with tempfile.TemporaryDirectory() as directory:
            app.DB_PATH = Path(directory) / "test.sqlite"
            app.DUPLICATE_BACKEND = "tfidf"
            try:
                app.init_db()
                with TestClient(app.app) as client:
                    bad_ward = client.post(
                        "/api/petitions",
                        json={
                            "text": "A live electric wire is hanging near the park.",
                            "summary": "Live wire near park.",
                            "department": "electricity",
                            "urgency": "high",
                            "urgency_reason": "Safety risk.",
                            "detected_language": "English",
                            "ward": "INVALID",
                            "source": "text",
                        },
                    )
                    self.assertEqual(bad_ward.status_code, 422)

                    created = client.post(
                        "/api/petitions",
                        json={
                            "text": "A live electric wire is hanging near the park.",
                            "summary": "Live wire near park.",
                            "department": "electricity",
                            "urgency": "high",
                            "urgency_reason": "Safety risk.",
                            "detected_language": "English",
                            "ward": "W-104",
                            "source": "text",
                            "duplicate_of": "CS-0001",
                        },
                    )
                    self.assertEqual(created.status_code, 200)
                    record = created.json()["record"]

                    filtered = client.get("/api/petitions?department=electricity&q=park")
                    self.assertEqual(filtered.status_code, 200)
                    petitions = filtered.json()["petitions"]
                    self.assertEqual(petitions[0]["duplicate_of"], "CS-0001")
                    self.assertNotIn("embedding", petitions[0])

                    patched = client.patch(
                        f"/api/petitions/{record['id']}",
                        json={"status": "Resolved"},
                    )
                    self.assertEqual(patched.status_code, 200)
                    self.assertEqual(
                        client.patch(
                            f"/api/petitions/{record['id']}",
                            json={"status": "Bogus"},
                        ).status_code,
                        422,
                    )
                    self.assertEqual(
                        client.patch("/api/petitions/999999", json={"status": "Resolved"}).status_code,
                        404,
                    )
                    dash = client.get("/api/dashboard")
                    self.assertEqual(dash.status_code, 200)
                    self.assertGreaterEqual(dash.json()["total"], 241)
            finally:
                app.DB_PATH = original_db_path
                app.DUPLICATE_BACKEND = original_backend


if __name__ == "__main__":
    unittest.main()
