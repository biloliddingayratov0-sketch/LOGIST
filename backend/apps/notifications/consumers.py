import asyncio
import time

from channels.db import database_sync_to_async
from channels.generic.websocket import AsyncJsonWebsocketConsumer
from rest_framework_simplejwt.authentication import JWTAuthentication
from rest_framework_simplejwt.tokens import AccessToken


@database_sync_to_async
def get_user(token):
    auth = JWTAuthentication()
    try:
        user = auth.get_user(auth.get_validated_token(token))
        if user.company and not user.company.is_active:
            return None
        return user
    except Exception:
        return None


class NotificationConsumer(AsyncJsonWebsocketConsumer):
    """Birinchi xabar: {"token": "<access>"}. Token URL da yuborilmaydi (logga tushmasligi uchun)."""

    group = None
    company_group = None
    expiry = None

    async def connect(self):
        await self.accept()
        self.timeout = asyncio.create_task(self.expire())

    async def expire(self):
        await asyncio.sleep(10)
        if not self.group:
            await self.close(code=4401)

    async def receive_json(self, content, **kwargs):
        if self.group:
            return
        token = content.get("token") if isinstance(content, dict) else None
        user = await get_user(token) if token else None
        if not user:
            return await self.close(code=4401)
        self.group = f"user_{user.pk}"
        await self.channel_layer.group_add(self.group, self.channel_name)
        if user.role == "SUPER_ADMIN":
            self.company_group = "company_all"
        elif user.role in ("DIRECTOR", "DISPATCHER") and user.company_id:
            self.company_group = f"company_{user.company_id}"
        if self.company_group:
            await self.channel_layer.group_add(self.company_group, self.channel_name)
        # Token muddati tugasa ulanish yopiladi: klient yangi token bilan qayta ulanadi va ruxsat qayta tekshiriladi.
        self.expiry = asyncio.create_task(self.close_later(max(0, AccessToken(token)["exp"] - time.time())))
        await self.send_json({"type": "ready"})

    async def close_later(self, seconds):
        await asyncio.sleep(seconds)
        await self.close(code=4401)

    async def event(self, message):
        await self.send_json(message["payload"])

    async def notify(self, event):
        await self.send_json({"type": "notification", "message": event["message"]})

    async def disconnect(self, code):
        self.timeout.cancel()
        if self.expiry:
            self.expiry.cancel()
        if self.company_group:
            await self.channel_layer.group_discard(self.company_group, self.channel_name)
        if self.group:
            await self.channel_layer.group_discard(self.group, self.channel_name)
