import secrets

from django.conf import settings
from django.core.cache import cache
from django.db import transaction
from django.db.models import Max
from django.utils.crypto import constant_time_compare
from rest_framework.decorators import api_view, authentication_classes, permission_classes, throttle_classes
from rest_framework.exceptions import ValidationError
from rest_framework.permissions import AllowAny, BasePermission
from rest_framework.response import Response
from rest_framework_simplejwt.tokens import AccessToken

from apps.accounts.models import User
from apps.accounts.views import IPThrottle, audit
from apps.companies.models import Company
from apps.notifications.models import Notification
from .models import TelegramLink


class IsBot(BasePermission):
    def has_permission(self, request, view):
        secret = settings.TELEGRAM_BOT_SECRET
        return len(secret) >= 32 and constant_time_compare(request.headers.get("X-Bot-Secret", ""), secret)


def bot_view(methods):
    return lambda view: api_view(methods)(authentication_classes([])(permission_classes([IsBot])(view)))


def active(user):
    return user.is_active and (user.company is None or user.company.is_active)


def telegram_id(request):
    value = str(request.data.get("telegram_id", ""))
    if not value.isdigit():
        raise ValidationError({"telegram_id": "Butun son."})
    return int(value)


@api_view(["POST"])
@throttle_classes([IPThrottle])
def code(request):
    """Kirgan foydalanuvchi uchun 5 daqiqalik bir martalik kod."""
    value = secrets.token_urlsafe(12)
    cache.set(f"tg_code_{value}", request.user.pk, 300)
    return Response({"code": value})


@bot_view(["POST"])
def link(request):
    tg = telegram_id(request)
    key = f"tg_code_{request.data.get('code', '')}"
    user_id = cache.get(key)
    if not user_id or not cache.delete(key):
        raise ValidationError({"code": "Kod yaroqsiz yoki muddati o'tgan."})
    user = User.objects.get(pk=user_id)
    TelegramLink.objects.filter(telegram_id=tg).delete()
    last = Notification.objects.filter(user=user).aggregate(v=Max("id"))["v"] or 0
    TelegramLink.objects.update_or_create(user=user, defaults={"telegram_id": tg, "last_sent_id": last})
    audit(user, "telegram_link")
    return Response({"role": user.role})


@bot_view(["POST"])
def token(request):
    item = TelegramLink.objects.select_related("user__company").filter(telegram_id=telegram_id(request)).first()
    if not item or not active(item.user):
        return Response(status=404)
    user = item.user
    return Response({"access": str(AccessToken.for_user(user)), "role": user.role,
                     "name": user.full_name or user.email})


@bot_view(["POST"])
def unlink(request):
    TelegramLink.objects.filter(telegram_id=telegram_id(request)).delete()
    return Response(status=204)


@bot_view(["GET", "POST"])
def outbox(request):
    if request.method == "POST":  # yuborilganini tasdiqlash
        TelegramLink.objects.filter(telegram_id=telegram_id(request), last_sent_id__lt=int(request.data["id"])).update(
            last_sent_id=int(request.data["id"]))
        return Response(status=204)
    rows = []
    for item in TelegramLink.objects.select_related("user__company"):
        if active(item.user):
            for n in Notification.objects.filter(user=item.user, id__gt=item.last_sent_id).order_by("id")[:10]:
                rows.append({"telegram_id": item.telegram_id, "id": n.pk, "message": n.message})
    return Response(rows)


@bot_view(["GET"])
def companies(request):
    return Response(list(Company.objects.filter(is_active=True).values("id", "name", "phone")[:50]))


@bot_view(["POST"])
@transaction.atomic
def register(request):
    """Mijoz ro'yxati. Telefonni bot Telegramning o'z kontakt tugmasi orqali oladi."""
    tg = telegram_id(request)
    phone = str(request.data.get("phone", "")).lstrip("+")
    name = str(request.data.get("name", "")).strip()[:200]
    if not (phone.isdigit() and 7 <= len(phone) <= 15):
        raise ValidationError({"phone": "Telefon raqami noto'g'ri."})
    if TelegramLink.objects.filter(telegram_id=tg).exists():
        raise ValidationError({"telegram_id": "Allaqachon ro'yxatdan o'tgansiz."})
    value = str(request.data.get("company", ""))
    company = Company.objects.filter(pk=value, is_active=True).first() if value.isdigit() else None
    if not company:
        raise ValidationError({"company": "Kompaniya topilmadi."})
    email = f"tg{tg}@telegram.local"
    user = User.objects.filter(email=email).first()
    if not user:
        user = User.objects.create_user(email, None, role="CUSTOMER", company=company, full_name=name, phone="+" + phone)
    elif user.role != "CUSTOMER" or not active(user):
        raise ValidationError({"telegram_id": "Akkaunt bloklangan."})
    TelegramLink.objects.filter(user=user).delete()
    TelegramLink.objects.create(user=user, telegram_id=tg)
    audit(user, "register")
    return Response({"role": user.role})


@bot_view(["POST"])
def support(request):
    item = TelegramLink.objects.select_related("user__company").filter(telegram_id=telegram_id(request)).first()
    company = item.user.company if item else None
    return Response({"name": company.name if company else "", "phone": company.phone if company else ""})