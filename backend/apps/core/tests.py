from unittest.mock import patch
from django.test import TestCase


class HealthTests(TestCase):
    def test_healthy(self):
        response = self.client.get("/api/v1/health/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["status"], "ok")

    def test_redis_down(self):
        with patch("apps.core.views.check_redis", side_effect=ConnectionError):
            response = self.client.get("/api/v1/health/")
        self.assertEqual(response.status_code, 503)
        self.assertEqual(response.json()["redis"], "error")
