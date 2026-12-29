from rest_framework.test import APITestCase
from apps.accounts.models import User
from apps.companies.models import Company
from apps.orders.models import Order


class DirectorTests(APITestCase):
    def setUp(self):
        self.a, self.b = Company.objects.create(name="A"), Company.objects.create(name="B")
        make = lambda e, r: User.objects.create_user(e, "Test-pass-123", role=r, company=self.a)
        self.boss, self.dispatcher = make("a@x.uz", "DIRECTOR"), make("d@x.uz", "DISPATCHER")
        for company in (self.a, self.b):
            Order.objects.create(company=company, number="1", customer_name="C", pickup_address="P",
                                 destination_address="D", weight_kg=1)

    def test_summary_is_scoped_and_hides_money_from_dispatcher(self):
        self.client.force_authenticate(self.boss)
        data = self.client.get("/api/v1/analytics/summary/").json()
        self.assertEqual(data["orders"], [{"status": "NEW", "count": 1}])
        self.assertIn("income", data)
        self.assertEqual(self.client.get("/api/v1/analytics/summary/?from=abc").status_code, 400)
        self.client.force_authenticate(self.dispatcher)
        self.assertNotIn("income", self.client.get("/api/v1/analytics/summary/").json())

    def test_director_edits_only_own_company(self):
        self.client.force_authenticate(self.boss)
        response = self.client.patch(f"/api/v1/companies/{self.a.pk}/", {"phone": "1", "is_active": False}, format="json")
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.json()["is_active"])
        url = f"/api/v1/companies/{self.b.pk}/"
        self.assertEqual(self.client.patch(url, {"phone": "1"}, format="json").status_code, 404)

    def test_report_uses_paid_money_and_export_is_scoped(self):
        self.client.force_authenticate(self.boss)
        for amount, status in (("10.10", "PAID"), ("0.20", "PAID"), ("99.00", "PENDING")):
            data = {"category": "=cmd", "amount": amount, "status": status, "spent_on": "2026-12-01"}
            self.assertEqual(self.client.post("/api/v1/expenses/", data).status_code, 201)
        series = self.client.get("/api/v1/analytics/report/?group=month").json()["series"]
        self.assertEqual(sum(float(r["expenses"]) for r in series), 10.30)
        response = self.client.get("/api/v1/analytics/export/?type=expenses&as=csv")
        self.assertIn("'=cmd", response.content.decode("utf-8-sig"))
        other = self.client.get(f"/api/v1/analytics/export/?type=orders&company={self.b.pk}")
        self.assertEqual(len(other.content.decode("utf-8-sig").strip().splitlines()), 2)
        pdf = self.client.get("/api/v1/analytics/export/?type=orders&as=pdf")
        self.assertTrue(pdf.content.startswith(b"%PDF"))
        self.client.force_authenticate(self.dispatcher)
        self.assertEqual(self.client.get("/api/v1/analytics/export/?type=orders").status_code, 403)
        self.assertNotIn("income", str(self.client.get("/api/v1/analytics/report/").json()))
