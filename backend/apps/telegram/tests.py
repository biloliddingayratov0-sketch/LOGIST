from django.core.cache import cache
from django.test import override_settings
from rest_framework.test import APIClient, APITestCase

from apps.accounts.models import User
from apps.companies.models import Company
from apps.notifications.models import Notification

SECRET = "s" * 40


@override_settings(TELEGRAM_BOT_SECRET=SECRET)
class TelegramTests(APITestCase):
    def setUp(self):
        cache.clear()
        self.company = Company.objects.create(name="A")
        self.user = User.objects.create_user("d@x.uz", "Test-pass-123", role="DRIVER", company=self.company)

    def bot(self, path, data, secret=SECRET):
        return APIClient().post(f"/api/v1/telegram/{path}/", data, format="json", HTTP_X_BOT_SECRET=secret)

    def test_link_is_one_time_and_secret_protected(self):
        self.client.force_authenticate(self.user)
        data = {"code": self.client.post("/api/v1/telegram/code/").json()["code"], "telegram_id": 5}
        self.assertEqual(self.bot("link", data, "wrong").status_code, 403)
        self.assertEqual(self.bot("link", data).status_code, 200)
        self.assertEqual(self.bot("link", {**data, "telegram_id": 6}).status_code, 400)
        self.assertEqual(self.bot("token", {"telegram_id": 5}).json()["role"], "DRIVER")
        self.assertEqual(self.bot("token", {"telegram_id": 6}).status_code, 404)
        Notification.objects.create(user=self.user, company=self.company, message="salom")
        rows = APIClient().get("/api/v1/telegram/outbox/", HTTP_X_BOT_SECRET=SECRET).json()
        self.assertEqual([r["message"] for r in rows], ["salom"])
        self.company.is_active = False
        self.company.save()
        self.assertEqual(self.bot("token", {"telegram_id": 5}).status_code, 404)

    def test_customer_registration_and_own_orders_only(self):
        data = {"telegram_id": 9, "phone": "998901112233", "name": "Ali", "company": self.company.pk}
        self.assertEqual(self.bot("register", data).status_code, 200)
        self.assertEqual(self.bot("register", data).status_code, 400)
        client = APIClient()
        client.credentials(HTTP_AUTHORIZATION="Bearer " + self.bot("token", {"telegram_id": 9}).json()["access"])
        order = {"cargo_description": "Un", "weight_kg": 5, "pickup_address": "A", "destination_address": "B",
                 "contact_phone": "+998901112233"}
        response = client.post("/api/v1/my-orders/", order, format="json")
        self.assertEqual(response.status_code, 201, response.content)
        self.assertEqual(client.get("/api/v1/orders/").status_code, 403)
        self.bot("register", {**data, "telegram_id": 10})
        other = APIClient()
        other.credentials(HTTP_AUTHORIZATION="Bearer " + self.bot("token", {"telegram_id": 10}).json()["access"])
        self.assertEqual(other.get(f"/api/v1/my-orders/{response.json()['id']}/").status_code, 404)
        self.bot("unlink", {"telegram_id": 9})
        self.assertEqual(self.bot("register", data).status_code, 200)
