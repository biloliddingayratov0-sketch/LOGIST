from asgiref.sync import async_to_sync
from channels.testing import WebsocketCommunicator
from django.test import TransactionTestCase
from rest_framework_simplejwt.tokens import AccessToken

from apps.accounts.models import User
from config.asgi import application
from .services import push


class SocketTests(TransactionTestCase):
    def test_authenticated_user_receives_push(self):
        user = User.objects.create_user("d@x.uz", "Test-pass-123")
        token = str(AccessToken.for_user(user))

        async def run():
            from asgiref.sync import sync_to_async
            socket = WebsocketCommunicator(application, "/ws/notifications/")
            await socket.connect()
            await socket.send_json_to({"token": token})
            self.assertEqual((await socket.receive_json_from())["type"], "ready")
            await sync_to_async(push)(user.pk, "salom")
            self.assertEqual((await socket.receive_json_from())["message"], "salom")
            await socket.disconnect()

        async_to_sync(run)()

    def test_bad_token_closed(self):
        async def run():
            socket = WebsocketCommunicator(application, "/ws/notifications/")
            await socket.connect()
            await socket.send_json_to({"token": "bad"})
            self.assertEqual((await socket.receive_output())["code"], 4401)

        async_to_sync(run)()


class AccessTests(TransactionTestCase):
    def test_status_and_broadcast_reach_only_targets(self):
        from rest_framework.test import APIClient
        from apps.companies.models import Company
        from .models import Notification

        a, b = Company.objects.create(name="A"), Company.objects.create(name="B")
        mine = User.objects.create_user("a@x.uz", "Test-pass-123", role="DIRECTOR", company=a)
        other = User.objects.create_user("b@x.uz", "Test-pass-123", role="DIRECTOR", company=b)
        boss = User.objects.create_superuser("s@x.uz", "Test-pass-123")
        client = APIClient()
        client.force_authenticate(mine)
        self.assertEqual(client.post("/api/v1/notifications/broadcast/", {"message": "x"}).status_code, 403)
        client.force_authenticate(boss)
        self.assertEqual(client.post("/api/v1/notifications/broadcast/", {"message": "x", "company": a.pk}).json()["sent"], 1)
        self.assertFalse(Notification.objects.filter(user=other).exists())
        client.force_authenticate(other)
        self.assertEqual(client.get(f"/api/v1/notifications/?user={mine.pk}").json()["count"], 0)
        self.assertEqual(client.patch(f"/api/v1/notifications/{Notification.objects.get().pk}/", {"is_read": True}).status_code, 404)
        client.force_authenticate(mine)
        self.assertEqual(client.post("/api/v1/notifications/read-all/").status_code, 204)
        self.assertEqual(client.get("/api/v1/notifications/unread-count/").json()["count"], 0)
        self.assertEqual(client.get("/api/v1/system/errors/").status_code, 403)
