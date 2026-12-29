from rest_framework.test import APITestCase
from apps.accounts.models import User
from apps.audit.models import AuditLog
from .models import Company


class AdminApiTests(APITestCase):
    def setUp(self):
        self.client.force_authenticate(User.objects.create_superuser("s@x.uz", "Test-pass-123"))

    def test_company_crud_is_audited_and_users_filtered_by_role(self):
        response = self.client.post("/api/v1/companies/", {"name": "A"}, format="json")
        self.assertEqual(response.status_code, 201, response.content)
        self.assertTrue(response.json()["is_active"])
        url = f"/api/v1/companies/{response.json()['id']}/"
        self.assertEqual(self.client.patch(url, {"is_active": False}, format="json").status_code, 200)
        self.assertEqual(AuditLog.objects.filter(entity="Company").count(), 2)
        self.assertEqual(self.client.get("/api/v1/users/?role=DRIVER").json()["count"], 0)
