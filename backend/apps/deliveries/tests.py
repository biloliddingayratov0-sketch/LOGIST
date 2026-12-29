from rest_framework.test import APITestCase
from apps.accounts.models import User
from apps.companies.models import Company
from apps.drivers.models import DriverProfile
from apps.orders.models import Order
from apps.vehicles.models import Vehicle


class FlowTests(APITestCase):
    def setUp(self):
        self.a, self.b = Company.objects.create(name="A"), Company.objects.create(name="B")
        make = lambda e, r, c: User.objects.create_user(e, "Test-pass-123", role=r, company=c)
        self.boss = make("a@x.uz", "DIRECTOR", self.a)
        self.other = make("b@x.uz", "DIRECTOR", self.b)
        self.driver_user = make("d@x.uz", "DRIVER", self.a)
        self.driver = DriverProfile.objects.create(company=self.a, user=self.driver_user, license_number="L1", phone="1")
        self.truck = Vehicle.objects.create(company=self.a, plate_number="01A", model="M", capacity_kg=1000)
        self.order = Order.objects.create(company=self.a, number="1", customer_name="C", pickup_address="P",
                                          destination_address="D", weight_kg=500)

    def assign(self):
        self.client.force_authenticate(self.boss)
        return self.client.post("/api/v1/deliveries/",
                                {"order": self.order.pk, "driver": self.driver.pk, "vehicle": self.truck.pk})

    def test_tenant_isolation(self):
        self.client.force_authenticate(self.other)
        self.assertEqual(self.client.get(f"/api/v1/orders/{self.order.pk}/").status_code, 404)
        self.assertEqual(self.client.get("/api/v1/orders/").json()["count"], 0)
        response = self.client.post("/api/v1/vehicle-documents/",
                                    {"vehicle": self.truck.pk, "kind": "k", "number": "1", "expires_on": "2027-01-01"})
        self.assertEqual(response.status_code, 400)

    def test_delivery_flow(self):
        response = self.assign()
        self.assertEqual(response.status_code, 201, response.content)
        url = f"/api/v1/deliveries/{response.json()['id']}/status/"
        self.client.force_authenticate(self.driver_user)
        self.assertEqual(self.client.post(url, {"status": "DELIVERED"}).status_code, 400)
        for status in ("PICKED_UP", "IN_TRANSIT", "DELIVERED"):
            response = self.client.post(url, {"status": status})
            self.assertEqual(response.status_code, 200, response.content)
        self.order.refresh_from_db()
        self.assertEqual(self.order.status, "DELIVERED")
        self.assertEqual(len(response.json()["history"]), 4)

    def test_permissions_and_login(self):
        self.assertEqual(self.client.get("/api/v1/orders/").status_code, 401)
        login = self.client.post("/api/v1/auth/login/", {"email": "d@x.uz", "password": "Test-pass-123", "client": "driver"})
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {login.json()['access']}")
        self.assertEqual(self.client.get("/api/v1/payments/").status_code, 403)
        self.assertEqual(self.client.get("/api/v1/analytics/summary/").status_code, 403)

    def test_create_and_duplicate(self):
        self.client.force_authenticate(self.boss)
        data = {"number": "2", "customer_name": "C", "pickup_address": "P", "destination_address": "D", "weight_kg": 5}
        response = self.client.post("/api/v1/orders/", data)
        self.assertEqual(response.status_code, 201, response.content)
        self.assertEqual(response.json()["company"], self.a.pk)
        self.assertIn(self.client.post("/api/v1/orders/", data).status_code, (400, 409))
        data.update(number="3", company=self.b.pk)
        self.assertEqual(self.client.post("/api/v1/orders/", data).json()["company"], self.a.pk)

    def test_driver_sees_order_and_sends_gps_only_when_active(self):
        pk = self.assign().json()["id"]
        self.client.force_authenticate(self.driver_user)
        self.assertEqual(self.client.get(f"/api/v1/deliveries/{pk}/").json()["order_detail"]["destination_address"], "D")
        point = {"delivery": pk, "latitude": "41.311100", "longitude": "69.279700", "recorded_at": "2026-12-01T10:00:00Z"}
        self.assertEqual(self.client.post("/api/v1/tracking/", point, format="json").status_code, 400)
        self.client.post(f"/api/v1/deliveries/{pk}/status/", {"status": "PICKED_UP"})
        self.assertEqual(self.client.post("/api/v1/tracking/", point, format="json").status_code, 201)

    def test_order_status_rules(self):
        self.client.force_authenticate(self.boss)
        url = f"/api/v1/orders/{self.order.pk}/"
        self.assertEqual(self.client.post(url + "status/", {"status": "DELIVERED"}).status_code, 400)
        self.assertEqual(self.client.post(url + "status/", {"status": "PENDING"}).status_code, 200)
        delivery = self.assign().json()["id"]
        self.assertEqual(self.client.patch(url, {"weight_kg": 9999}, format="json").status_code, 400)
        self.assertEqual(self.client.delete(url).status_code, 400)
        self.client.post(f"/api/v1/deliveries/{delivery}/status/", {"status": "CANCELLED"})
        data = self.client.get(url).json()
        self.assertEqual(data["status"], "PENDING")
        self.assertEqual([h["status"] for h in data["history"]], ["PENDING", "ASSIGNED", "PENDING"][::-1])

    def test_broken_vehicle_and_inactive_driver_rejected(self):
        self.truck.condition = "BROKEN"
        self.truck.save()
        self.assertEqual(self.assign().status_code, 400)
        self.truck.condition = "OK"
        self.truck.save()
        self.driver.is_active = False
        self.driver.save()
        self.assertEqual(self.assign().status_code, 400)

    def test_vehicle_cannot_take_other_company_driver(self):
        self.client.force_authenticate(self.other)
        response = self.client.post("/api/v1/vehicles/", {"plate_number": "9", "model": "M", "capacity_kg": 1, "driver": self.driver.pk})
        self.assertEqual(response.status_code, 400)

    def test_driver_rejects_assignment(self):
        pk = self.assign().json()["id"]
        url = f"/api/v1/deliveries/{pk}/reject/"
        self.client.force_authenticate(self.driver_user)
        response = self.client.post(url, {"reason": "Mashina band"})
        self.assertEqual(response.status_code, 200, response.content)
        self.assertEqual(response.json()["status"], "CANCELLED")
        self.order.refresh_from_db()
        self.assertEqual(self.order.status, "PENDING")
        self.assertEqual(self.client.post(url).status_code, 400)
        self.assertEqual(self.assign().status_code, 201)

    def test_driver_accepts_assignment(self):
        pk = self.assign().json()["id"]
        url = f"/api/v1/deliveries/{pk}/"
        self.client.force_authenticate(self.driver_user)
        response = self.client.post(url + "accept/")
        self.assertEqual(response.status_code, 200, response.content)
        self.assertTrue(response.json()["accepted_at"])
        self.assertEqual(self.client.post(url + "accept/").status_code, 400)
        self.assertEqual(self.client.post(url + "reject/").status_code, 400)

    def test_recommendations(self):
        self.truck.driver = self.driver
        self.truck.save()
        url = f"/api/v1/orders/{self.order.pk}/recommendations/"
        self.client.force_authenticate(self.driver_user)
        self.assertEqual(self.client.get(url).status_code, 403)
        self.client.force_authenticate(self.other)
        self.assertEqual(self.client.get(url).status_code, 404)
        self.client.force_authenticate(self.boss)
        self.assertEqual(self.client.get(url).json()[0]["driver"], self.driver.pk)
        self.assign()
        self.assertEqual(self.client.get(url).json(), [])

    def test_truck_route_requirements(self):
        from .here import decode
        self.assertEqual(decode("BFoz5xJ67i1B1B7PzIhaxL7Y"),
                         [[50.10228, 8.69821], [50.10201, 8.69567], [50.10063, 8.6915], [50.09878, 8.68752]])
        pk = self.assign().json()["id"]
        self.client.force_authenticate(self.driver_user)
        url = f"/api/v1/deliveries/{pk}/route/?lat=41.3&lng=69.2"
        self.assertEqual(self.client.get(url).status_code, 400)
