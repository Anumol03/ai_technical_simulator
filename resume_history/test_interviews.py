from unittest.mock import patch
from django.contrib.auth import get_user_model
from django.test import TestCase
from resume_history.models import InterviewSession


class InterviewTests(TestCase):
    def setUp(self):
        self.alice = get_user_model().objects.create_user(username="alice", password="pass")
        self.bob = get_user_model().objects.create_user(username="bob", password="pass")
        self.client.force_login(self.alice)

    @patch("ai_technical_support.interviews.ask_model")
    def test_interview_lifecycle_and_user_isolation(self, model):
        model.return_value = {"questions": [f"Question {i}?" for i in range(5)]}
        response = self.client.post("/api/interviews/", {"role": "Python developer", "level": "Senior", "topics": ["Python"]}, content_type="application/json")
        self.assertEqual(response.status_code, 201)
        interview = response.json()
        self.assertEqual(model.call_args.args[1]["experience_level"], "Senior")
        model.return_value = {"score": 80, "feedback": "Good answer", "strengths": ["Clear"], "improvements": ["More detail"], "sample_answer": "Example"}
        for i in range(5):
            response = self.client.post(f"/api/interviews/{interview['id']}/answer/", {"question_index": i, "answer": "My answer"}, content_type="application/json")
            self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["overall_score"], 80)
        self.assertIsNotNone(response.json()["completed_at"])
        self.assertEqual(len(self.client.get('/api/interviews/').json()), 1)
        self.client.force_login(self.bob)
        self.assertEqual(self.client.get('/api/interviews/').json(), [])
        self.assertEqual(self.client.post(f"/api/interviews/{interview['id']}/answer/", {"question_index": 0, "answer": "answer"}, content_type="application/json").status_code, 404)

    @patch("ai_technical_support.interviews.ask_model", side_effect=RuntimeError("Ollama unavailable"))
    def test_model_failure_does_not_create_session(self, model):
        response = self.client.post('/api/interviews/', {"role": "Developer", "level": "Entry level", "topics": []}, content_type="application/json")
        self.assertEqual(response.status_code, 503)
        self.assertEqual(InterviewSession.objects.count(), 0)

    def test_rejects_anonymous_and_invalid_requests(self):
        self.assertEqual(self.client.post('/api/interviews/', {"role": "", "level": "Senior"}, content_type="application/json").status_code, 400)
        self.client.logout()
        self.assertIn(self.client.get('/api/interviews/').status_code, (401, 403))
