from rest_framework.test import APITestCase
from apps.accounts.models import User
from apps.audit.models import AuditLog
from apps.companies.models import Company


class FinanceTests(APITestCase):
    def setUp(self):
        company = Company.objects.create(name="A")
        self.boss = User.objects.create_user("a@x.uz", "Test-pass-123", role="DIRECTOR", company=company)
        self.client.force_authenticate(self.boss)

    def test_expense_audit_archive_and_summary(self):
        data = {"category": "fuel", "amount": "100.00", "spent_on": "2026-12-01"}
        response = self.client.post("/api/v1/expenses/", data)
        self.assertEqual(response.status_code, 201, response.content)
        self.assertEqual(float(self.client.get("/api/v1/analytics/summary/").json()["expenses"]), 100)
        self.assertEqual(self.client.delete(f"/api/v1/expenses/{response.json()['id']}/").status_code, 204)
        self.assertEqual(list(AuditLog.objects.order_by("id").values_list("action", flat=True)), ["create", "archive"])
        self.assertEqual(self.client.get("/api/v1/expenses/").json()["count"], 0)

    def test_negative_amount_rejected(self):
        data = {"category": "fuel", "amount": "-1", "spent_on": "2026-12-01"}
        self.assertEqual(self.client.post("/api/v1/expenses/", data).status_code, 400)
