from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase


class ResumeHistoryTests(TestCase):
    def test_successful_analysis_is_saved_for_the_current_user_only(self):
        users = get_user_model().objects
        alice = users.create_user(username="alice", password="password")
        bob = users.create_user(username="bob", password="password")
        self.client.force_login(alice)
        report = {"overall_score": 80, "skills": [{"name": "Python"}]}
        with patch("ai_technical_support.analyzer_spacy.analyze", return_value=report):
            response = self.client.post("/api/resume/analyze/", {
                "resume": SimpleUploadedFile("resume.docx", b"sample"),
                "job_description": "Python developer",
            })
        self.assertEqual(response.status_code, 200)
        history = self.client.get("/api/resume/history/").json()
        self.assertEqual(len(history), 1)
        self.assertEqual(history[0]["result"], report)
        self.assertEqual(history[0]["job_description"], "Python developer")
        self.client.force_login(bob)
        self.assertEqual(self.client.get("/api/resume/history/").json(), [])

    def test_anonymous_users_cannot_view_history(self):
        self.assertIn(self.client.get("/api/resume/history/").status_code, (401, 403))
