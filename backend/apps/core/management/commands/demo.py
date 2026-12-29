from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from apps.accounts.models import User
from apps.companies.models import Company
from apps.deliveries.models import Delivery
from apps.drivers.models import DriverProfile
from apps.orders.models import Order
from apps.vehicles.models import Vehicle

PASSWORD = "Logix#2026"


class Command(BaseCommand):
    help = "Faqat lokal sinov uchun hisoblar va bitta buyurtma"

    @transaction.atomic
    def handle(self, *args, **options):
        if not settings.LOCAL_MODE:
            raise CommandError("Faqat LOCAL_MODE da.")
        company, _ = Company.objects.get_or_create(name="Demo Logistika")
        users = {}
        for email, role in (("admin@demo.uz", "SUPER_ADMIN"), ("direktor@demo.uz", "DIRECTOR"), ("haydovchi@demo.uz", "DRIVER")):
            user = User.objects.filter(email=email).first()
            if not user:
                admin = role == "SUPER_ADMIN"
                user = User.objects.create_user(email, PASSWORD, role=role, company=None if admin else company,
                                                is_superuser=admin)
            users[role] = user
        driver, _ = DriverProfile.objects.get_or_create(
            user=users["DRIVER"], defaults={"company": company, "license_number": "DEMO-1", "phone": "+998901234567"})
        if not Order.objects.filter(company=company, number="DEMO-1").exists():
            vehicle, _ = Vehicle.objects.get_or_create(company=company, plate_number="01 D 001 AA",
                                                       defaults={"model": "Isuzu", "capacity_kg": 3000})
            order = Order.objects.create(company=company, number="DEMO-1", customer_name="Demo mijoz", weight_kg=500,
                                         pickup_address="Chorsu bozori, Toshkent",
                                         destination_address="Toshkent xalqaro aeroporti", status="ASSIGNED")
            Delivery.objects.create(company=company, order=order, driver=driver, vehicle=vehicle)
