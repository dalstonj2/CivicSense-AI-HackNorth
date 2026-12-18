import os
import unittest
import tempfile
from pathlib import Path
from unittest.mock import patch

from fastapi.testclient import TestClient

import app


class ApplicationTests(unittest.TestCase):
    def setUp(self):
        self.original_db_path = app.DB_PATH
        self.temp_directory = tempfile.TemporaryDirectory()
        app.DB_PATH = Path(self.temp_directory.name) / "test.sqlite"
        app.init_db()
        self.client = TestClient(app.app)
        self.email_counter = 0

    def tearDown(self):
        app.DB_PATH = self.original_db_path
        self.temp_directory.cleanup()

    def register_account(self, client, role="user", admin_key=None):
        self.email_counter += 1
        with patch.dict(os.environ, {"CIVICSENSE_ADMIN_REGISTRATION_KEY": "test-admin-key"}):
            return client.post(
                "/api/auth/register",
                json={
                    "name": "CivicSense Tester",
                    "email": f"tester{self.email_counter}@example.test",
                    "password": "test-password-123",
                    "role": role,
                    "admin_key": admin_key,
                },
            )

    def test_registration_login_logout_and_user_page_access(self):
        registered = self.register_account(self.client)
        self.assertEqual(registered.status_code, 200, registered.text)
        self.assertIn("civicsense_session", self.client.cookies)
        self.assertIn("httponly", registered.headers["set-cookie"].lower())
        self.assertIn("samesite=lax", registered.headers["set-cookie"].lower())
        self.assertEqual(self.client.get("/api/auth/me").json()["user"]["role"], "user")
        self.assertEqual(self.client.get("/register").status_code, 200)
        self.assertEqual(self.client.get("/map", follow_redirects=False).status_code, 303)

        email = registered.json()["user"]["email"]
        self.client.post("/api/auth/logout")
        self.assertIsNone(self.client.get("/api/auth/me").json()["user"])
        self.assertEqual(self.client.get("/register", follow_redirects=False).status_code, 303)
        self.assertEqual(
            self.client.post("/api/auth/login", json={"email": email, "password": "wrong-password"}).status_code,
            401,
        )
        self.assertEqual(
            self.client.post(
                "/api/auth/login",
                json={"email": email, "password": "test-password-123"},
            ).status_code,
            200,
        )

    def test_admin_registration_requires_key_and_user_cannot_update_status(self):
        with patch.dict(os.environ, {"CIVICSENSE_ADMIN_REGISTRATION_KEY": ""}):
            denied = self.client.post(
                "/api/auth/register",
                json={
                    "name": "Unverified Admin",
                    "email": "admin@example.test",
                    "password": "test-password-123",
                    "role": "admin",
                },
            )
        self.assertEqual(denied.status_code, 403)

        user_client = TestClient(app.app)
        self.assertEqual(self.register_account(user_client).status_code, 200)
        self.assertEqual(
            user_client.patch("/api/petitions/1", json={"status": "Resolved"}).status_code,
            403,
        )
        self.assertEqual(user_client.get("/evaluation", follow_redirects=False).status_code, 303)

        admin_client = TestClient(app.app)
        registered_admin = self.register_account(admin_client, "admin", "test-admin-key")
        self.assertEqual(registered_admin.status_code, 200, registered_admin.text)
        self.assertEqual(registered_admin.json()["user"]["role"], "admin")
        self.assertEqual(
            admin_client.patch("/api/petitions/1", json={"status": "Resolved"}).status_code,
            200,
        )
        self.assertEqual(admin_client.get("/map").status_code, 200)

    def test_admin_can_manage_wards_with_removal_safeguards(self):
        user_client = TestClient(app.app)
        self.assertEqual(self.register_account(user_client).status_code, 200)
        self.assertEqual(user_client.get("/settings/wards", follow_redirects=False).status_code, 303)
        self.assertEqual(
            user_client.post(
                "/api/wards",
                json={"code": "W-777", "name": "New Ward", "lat": 13.0, "lng": 80.2},
            ).status_code,
            403,
        )

        admin_client = TestClient(app.app)
        self.assertEqual(self.register_account(admin_client, "admin", "test-admin-key").status_code, 200)
        added = admin_client.post(
            "/api/wards",
            json={"code": "W-777", "name": "New Ward", "lat": 13.0, "lng": 80.2},
        )
        self.assertEqual(added.status_code, 200, added.text)
        wards = admin_client.get("/api/wards").json()["wards"]
        self.assertIn("W-777", {ward["code"] for ward in wards})
        self.assertIn("New Ward", user_client.get("/").text)
        self.assertEqual(admin_client.get("/settings/wards").status_code, 200)
        duplicate_code = admin_client.post(
            "/api/wards",
            json={"code": "W-777", "name": "Another Ward", "lat": 13.0, "lng": 80.2},
        )
        self.assertEqual(duplicate_code.status_code, 409)
        duplicate_name = admin_client.post(
            "/api/wards",
            json={"code": "W-778", "name": "New Ward", "lat": 13.0, "lng": 80.2},
        )
        self.assertEqual(duplicate_name.status_code, 409)
        self.assertEqual(admin_client.delete("/api/wards/W-104").status_code, 409)
        self.assertEqual(admin_client.delete("/api/wards/W-777").status_code, 200)
        self.assertEqual(admin_client.delete("/api/wards/W-777").status_code, 404)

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
        client = self.client
        self.assertEqual(self.register_account(client).status_code, 200)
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
                    self.assertEqual(self.register_account(client).status_code, 200)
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
                    self.assertEqual(self.register_account(client).status_code, 200)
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
                    self.assertEqual(
                        self.register_account(client, "admin", "test-admin-key").status_code,
                        200,
                    )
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

    def test_local_summarizer_extracts_core_complaint_without_greetings(self):
        long_petition = (
            "Respected Sir, I am a resident of Gandhi Road in Anna Nagar. "
            "For the past 4 days, sewage water has been mixing into our drinking water pipeline near the school. "
            "Please take immediate action. Thanking you, Ravi."
        )
        summary = app.summarize_locally(long_petition, "water", "high", "English")
        self.assertTrue(summary.startswith("[Water · High]"))
        self.assertIn("sewage water", summary.lower())
        self.assertNotIn("respected sir", summary.lower())
        self.assertNotIn("thanking you", summary.lower())
        self.assertLessEqual(len(summary.split()), 25)

        tamil = "குடிநீர் குழாயில் கழிவுநீர் கலப்பதால் எங்கள் பகுதியில் உள்ளவர்கள் மாசடைந்த தண்ணீரைப் பெறுகின்றனர்."
        tamil_summary = app.summarize_locally(tamil, "water", "high", "Tamil")
        self.assertTrue(tamil_summary.startswith("[Tamil · Water · High]"))


if __name__ == "__main__":
    unittest.main()
