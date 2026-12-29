"""Botning haqiqiy kodi haqiqiy backendga HTTP orqali ulanadi (Telegramning o'zi taqlid qilinadi).
Ishlashi uchun: pip install -r ../telegram-bot/requirements.txt"""
import asyncio
import sys
import unittest
from datetime import datetime, timezone
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock

from django.core.cache import cache
from django.test import LiveServerTestCase, override_settings
from rest_framework.test import APIClient

from apps.accounts.models import User
from apps.companies.models import Company
from apps.drivers.models import DriverProfile
from apps.orders.models import Order
from apps.tracking.models import GPSLocation
from apps.vehicles.models import Vehicle

sys.path.append(str(Path(__file__).resolve().parents[3] / "telegram-bot"))
try:
    from aiogram.fsm.context import FSMContext
    from aiogram.fsm.storage.base import StorageKey
    from aiogram.fsm.storage.memory import MemoryStorage

    from bot import handlers, office, order
    from bot.api import Api
except ImportError:
    order = None

SECRET = "s" * 40


@unittest.skipIf(order is None, "bot kutubxonalari o'rnatilmagan")
@override_settings(TELEGRAM_BOT_SECRET=SECRET, STATIC_URL="/static/")
class FullFlowTests(LiveServerTestCase):
    def test_customer_to_delivery(self):
        cache.clear()
        company = Company.objects.create(name="A")
        make = lambda e, r: User.objects.create_user(e, "Test-pass-123", role=r, company=company)
        boss, driver_user = make("a@x.uz", "DIRECTOR"), make("d@x.uz", "DRIVER")
        driver = DriverProfile.objects.create(company=company, user=driver_user, license_number="1", phone="1")
        truck = Vehicle.objects.create(company=company, plate_number="1", model="M", capacity_kg=1000)
        codes = {}
        for tg, user in ((1, boss), (2, driver_user)):
            client = APIClient()
            client.force_authenticate(user)
            codes[tg] = client.post("/api/v1/telegram/code/").json()["code"]

        def event(tg, **extra):
            return SimpleNamespace(from_user=SimpleNamespace(id=tg, full_name="Ali"), answer=AsyncMock(), **extra)

        def message(tg, text=None, **extra):
            return event(tg, **{"text": text, "location": None, "contact": None, **extra})

        def state(tg):
            return FSMContext(storage, StorageKey(bot_id=1, chat_id=tg, user_id=tg))

        storage = MemoryStorage()

        async def bot_flow():
            api = Api(self.live_server_url + "/api/v1", SECRET)
            for tg, code in codes.items():
                await handlers.start(message(tg, "/start"), SimpleNamespace(args=code), api, state(tg))
            await api.request("POST", "telegram/register/", json={
                "telegram_id": 3, "phone": "998901112233", "name": "Ali", "company": company.pk})
            customer = state(3)
            await customer.set_state(order.Form.filling)
            await customer.set_data({"step": 0})
            for text in ("Un", "Qoplarda", "500", "Toshkent", "Samarqand", "31.12.2099", "+998901112233", order.CONFIRM):
                await order.filling(message(3, text), customer, api)
            return api

        async def office_flow(order_id):
            api = Api(self.live_server_url + "/api/v1", SECRET)
            call = event(1, data=f"av:{order_id}:{driver.pk}:{truck.pk}", message=AsyncMock())
            await office.assign(call, api)

        async def driver_flow(delivery_id):
            api = Api(self.live_server_url + "/api/v1", SECRET)
            call = event(2, data=f"st:{delivery_id}:PICKED_UP", message=AsyncMock())
            await handlers.change_status(call, api)
            sharing = state(2)
            await sharing.update_data(share=delivery_id, sent=0)
            await office.location(message(2, location=SimpleNamespace(latitude=41.3, longitude=69.2), edit_date=None,
                                          forward_origin=None, date=datetime.now(timezone.utc)), sharing, api)

        asyncio.run(bot_flow())
        created = Order.objects.get()
        self.assertEqual((created.customer.phone, created.status), ("+998901112233", "NEW"))
        asyncio.run(office_flow(created.pk))
        created.refresh_from_db()
        self.assertEqual(created.status, "ASSIGNED")
        asyncio.run(driver_flow(created.delivery_set.get().pk))
        created.refresh_from_db()
        self.assertEqual(created.status, "PICKUP")
        self.assertEqual(GPSLocation.objects.count(), 1)
