"""Haydovchi web paneli: parol -> emailga 6 xonali kod -> kirish."""
import logging
import secrets

from django.conf import settings
from django.contrib.auth import authenticate
from django.contrib.auth.hashers import check_password, make_password
from django.contrib.auth.password_validation import validate_password
from django.core.cache import cache
from django.core.exceptions import ValidationError as DjangoError
from django.core.mail import send_mail
from django.core.validators import validate_email
from django.db import transaction
from rest_framework.decorators import throttle_classes
from rest_framework.exceptions import ValidationError
from rest_framework.response import Response

from apps.companies.models import Company
from apps.drivers.models import DriverProfile
from .models import User
from .views import EmailThrottle, IPThrottle, allowed, audit, client_of, public, token_response

CLIENT = "driver-web"
TTL = 600
logger = logging.getLogger(__name__)


def error(message):
    return ValidationError({"code": message})


def inputs(request):
    if client_of(request) != CLIENT:
        raise error("Faqat haydovchi web paneli uchun.")
    return str(request.data.get("email", "")).strip().lower(), str(request.data.get("password", ""))


def send_code(email, pending):
    value = f"{secrets.randbelow(10**6):06d}"
    cache.set(f"code_{email}", {**pending, "hash": make_password(value), "tries": 0}, TTL)
    if settings.LOCAL_MODE:  # sinov rejimi: kod terminalda ham ko'rinadi
        print(f"\n===== {email} uchun tasdiqlash kodi: {value} =====\n", flush=True)
    try:
        send_mail("LOGIX tasdiqlash kodi", f"Kodingiz: {value}\n10 daqiqa amal qiladi.", None, [email])
    except Exception:
        logger.exception("Kod emailga yuborilmadi")
        if not settings.LOCAL_MODE:
            raise error("Email yuborilmadi. Keyinroq urinib ko'ring.")
        return Response({"sent": False})
    return Response({"sent": "smtp" in settings.EMAIL_BACKEND})


@public
@throttle_classes([IPThrottle, EmailThrottle])
def login_code(request):
    email, password = inputs(request)
    user = authenticate(email=email, password=password)
    if not user or not allowed(user, CLIENT):
        return Response({"error": {"code": 401, "message": "Email yoki parol noto'g'ri, yoki bu haydovchi hisobi emas."}}, status=401)
    return send_code(email, {"user": user.pk})


@public
@throttle_classes([IPThrottle, EmailThrottle])
def register(request):
    # O'zi ro'yxatdan o'tish faqat lokal sinovda: productionda haydovchini direktor taklif qiladi.
    if not settings.LOCAL_MODE:
        raise error("Ro'yxatdan o'tish o'chirilgan. Direktorga murojaat qiling.")
    email, password = inputs(request)
    try:
        validate_email(email)
        validate_password(password)
    except DjangoError as e:
        raise error(" ".join(e.messages))
    if not password or User.objects.filter(email=email).exists():
        raise error("Bu email band (masalan, admin hisobi). Kirishdan foydalaning yoki boshqa email yozing.")
    return send_code(email, {"new_password": make_password(password)})


@public
@throttle_classes([IPThrottle])
def verify(request):
    email, _ = inputs(request)
    key = f"code_{email}"
    pending = cache.get(key)
    if not pending:
        raise error("Kod muddati o'tgan. Qaytadan boshlang.")
    if not check_password(str(request.data.get("code", "")).strip(), pending["hash"]):
        pending["tries"] += 1
        if pending["tries"] >= 5:
            cache.delete(key)
            raise error("Urinishlar tugadi. Qaytadan boshlang.")
        cache.set(key, pending, TTL)
        raise error("Kod noto'g'ri.")
    if not cache.delete(key):
        raise error("Kod ishlatilgan.")
    with transaction.atomic():
        if "user" in pending:
            user = User.objects.get(pk=pending["user"])
        else:
            company, _ = Company.objects.get_or_create(name="Demo Logistika")
            user = User.objects.create(email=email, password=pending["new_password"], role="DRIVER", company=company)
            DriverProfile.objects.create(user=user, company=company, license_number=f"YANGI-{user.pk}", phone="-")
        if not allowed(user, CLIENT):
            raise error("Ruxsat yo'q.")
        user.email_verified = True
        user.save(update_fields=["email_verified", "updated_at"])
        audit(user, "login")
    return token_response(user, CLIENT)
