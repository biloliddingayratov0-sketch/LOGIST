from rest_framework.test import APITestCase
from apps.accounts.models import User
from apps.companies.models import Company


class PlaceTests(APITestCase):
    def test_roles_and_tenant(self):
        a, b = Company.objects.create(name="A"), Company.objects.create(name="B")
        make = lambda e, r, c: User.objects.create_user(e, "Test-pass-123", role=r, company=c)
        self.client.force_authenticate(make("a@x.uz", "DIRECTOR", a))
        data = {"kind": "FUEL", "name": "F", "latitude": "41.3", "longitude": "69.2"}
        self.assertEqual(self.client.post("/api/v1/places/", data).status_code, 201)
        self.client.force_authenticate(make("d@x.uz", "DRIVER", a))
        self.assertEqual(self.client.get("/api/v1/places/").json()["count"], 1)
        self.assertEqual(self.client.post("/api/v1/places/", data).status_code, 403)
        self.client.force_authenticate(make("b@x.uz", "DIRECTOR", b))
        self.assertEqual(self.client.get("/api/v1/places/").json()["count"], 0)
