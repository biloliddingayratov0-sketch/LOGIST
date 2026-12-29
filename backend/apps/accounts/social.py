"""Haydovchi web paneli: Google yoki Facebook orqali kirish. Token serverda tekshiriladi."""
import json
import os
from urllib.parse import urlencode
from urllib.request import urlopen

from rest_framework.decorators import throttle_classes
from rest_framework.exceptions import ValidationError
from rest_framework.response import Response

from .models import User
from .views import IPThrottle, allowed, audit, client_of, public, token_response


def fetch(url, **params):
    try:
        with urlopen(f"{url}?{urlencode(params)}", timeout=10) as response:
            return json.load(response)
    except (OSError, ValueError):
        raise ValidationError({"token": "Token tekshirilmadi. Qayta urinib ko'ring."})


def google_email(token):
    client_id = os.environ.get("GOOGLE_CLIENT_ID")
    data = fetch("https://oauth2.googleapis.com/tokeninfo", id_token=token)
    ok = client_id and data.get("aud") == client_id and str(data.get("email_verified")) == "true"
    return data.get("email") if ok else None


def facebook_email(token):
    app_id, secret = os.environ.get("FACEBOOK_APP_ID"), os.environ.get("FACEBOOK_APP_SECRET")
    if not app_id or not secret:
        return None
    info = fetch("https://graph.facebook.com/debug_token", input_token=token, access_token=f"{app_id}|{secret}").get("data", {})
    if not info.get("is_valid") or info.get("app_id") != app_id:
        return None
    return fetch("https://graph.facebook.com/me", fields="email", access_token=token).get("email")


PROVIDERS = {"google": google_email, "facebook": facebook_email}


@public
@throttle_classes([IPThrottle])
def social(request):
    if client_of(request) != "driver-web":
        raise ValidationError({"client": "Faqat haydovchi web paneli uchun."})
    check = PROVIDERS.get(request.data.get("provider"))
    email = check and check(str(request.data.get("token", "")))
    # Faqat bazada bor haydovchi kira oladi: yangi hisob ochilmaydi.
    user = User.objects.filter(email=email.strip().lower()).first() if email else None
    if not user or not allowed(user, "driver-web"):
        return Response({"error": {"code": 401, "message": "Bu email bilan haydovchi hisobi topilmadi yoki sozlama to'liq emas."}}, status=401)
    audit(user, "login")
    return token_response(user, "driver-web")
