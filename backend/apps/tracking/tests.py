from asgiref.sync import async_to_sync, sync_to_async
from channels.testing import WebsocketCommunicator
from django.test import TransactionTestCase
from rest_framework.test import APIClient
from rest_framework_simplejwt.tokens import AccessToken

from apps.accounts.models import User
from apps.companies.models import Company
from apps.deliveries.models import Delivery
from apps.drivers.models import DriverProfile
from apps.orders.models import Order
from apps.vehicles.models import Vehicle
from config.asgi import application


class LiveTests(TransactionTestCase):
    def setUp(self):
        a, b = Company.objects.create(name="A"), Company.objects.create(name="B")
        make = lambda e, r, c: User.objects.create_user(e, "Test-pass-123", role=r, company=c)
        self.boss, self.other = make("a@x.uz", "DIRECTOR", a), make("b@x.uz", "DIRECTOR", b)
        self.driver = make("d@x.uz", "DRIVER", a)
        profile = DriverProfile.objects.create(company=a, user=self.driver, license_number="1", phone="1")
        truck = Vehicle.objects.create(company=a, plate_number="1", model="M", capacity_kg=10)
        order = Order.objects.create(company=a, number="1", customer_name="C", pickup_address="P",
                                     destination_address="D", weight_kg=1)
        self.delivery = Delivery.objects.create(company=a, order=order, driver=profile, vehicle=truck, status="IN_TRANSIT")

    def client_for(self, user):
        client = APIClient()
        client.force_authenticate(user)
        return client

    def send_point(self, latitude):
        point = {"delivery": self.delivery.pk, "latitude": latitude, "longitude": "69.000000", "recorded_at": "2026-12-01T10:00:00Z"}
        return self.client_for(self.driver).post("/api/v1/tracking/", point, format="json")

    async def connect(self, user):
        socket = WebsocketCommunicator(application, "/ws/live/")
        await socket.connect()
        await socket.send_json_to({"token": str(await sync_to_async(AccessToken.for_user)(user))})
        self.assertEqual((await socket.receive_json_from())["type"], "ready")
        return socket

    def test_location_reaches_only_own_company_also_after_reconnect(self):
        async def run():
            mine, foreign = await self.connect(self.boss), await self.connect(self.other)
            for latitude in ("41.000000", "41.100000"):
                self.assertEqual((await sync_to_async(self.send_point)(latitude)).status_code, 201)
                self.assertEqual((await mine.receive_json_from())["type"], "location")
                self.assertTrue(await foreign.receive_nothing())
                await mine.disconnect()
                mine = await self.connect(self.boss)
            await mine.disconnect()
            await foreign.disconnect()

        async_to_sync(run)()

    def test_live_positions_are_scoped(self):
        self.send_point("41.000000")
        self.send_point("95")
        url = "/api/v1/tracking/live/"
        self.assertEqual(len(self.client_for(self.boss).get(url).json()), 1)
        self.assertEqual(self.client_for(self.other).get(url).json(), [])
        self.assertEqual(self.client_for(self.driver).get(url).status_code, 403)
