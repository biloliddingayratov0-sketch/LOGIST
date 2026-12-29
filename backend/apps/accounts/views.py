from django.conf import settings
from django.contrib.auth import authenticate
from django.contrib.auth.password_validation import validate_password
from django.contrib.auth.tokens import PasswordResetTokenGenerator, default_token_generator
from django.core.exceptions import ValidationError as DjangoError
from django.core.mail import send_mail
from django.db import transaction
from django.shortcuts import get_object_or_404
from django.utils import timezone
from django.utils.crypto import get_random_string
from django.utils.encoding import force_bytes
from django.utils.http import urlsafe_base64_decode, urlsafe_base64_encode
from rest_framework import serializers, viewsets
from rest_framework.decorators import api_view, authentication_classes, permission_classes, throttle_classes
from rest_framework.exceptions import AuthenticationFailed, PermissionDenied, ValidationError
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.throttling import SimpleRateThrottle
from rest_framework_simplejwt.exceptions import TokenError
from rest_framework_simplejwt.token_blacklist.models import BlacklistedToken, OutstandingToken
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework_simplejwt.utils import get_md5_hash_password

from apps.audit.models import AuditLog
from apps.telegram.models import TelegramLink
from apps.core.base import RolePermission
from .models import User

CLIENTS = {"admin": {"SUPER_ADMIN"}, "director": {"DIRECTOR", "DISPATCHER"}, "driver": {"DRIVER"}, "driver-web": {"DRIVER"}}


class IPThrottle(SimpleRateThrottle):
    scope = "auth_ip"

    def get_cache_key(self, request, view):
        return f"throttle_ip_{self.get_ident(request)}"


class EmailThrottle(SimpleRateThrottle):
    scope = "auth_email"

    def get_cache_key(self, request, view):
        email = str(request.data.get("email", "")).strip().lower()
        return f"throttle_email_{email}" if email else None


def audit(user, action, target=None):
    target = target or user
    AuditLog.objects.create(user=user, company_id=target.company_id, action=action, entity="User", entity_id=target.pk)


def revoke_all(user):
    for token in OutstandingToken.objects.filter(user=user):
        BlacklistedToken.objects.get_or_create(token=token)


def profile(user):
    return {"id": user.pk, "email": user.email, "full_name": user.full_name, "role": user.role, "company": user.company_id}


def client_of(request):
    client = request.data.get("client")
    if client not in CLIENTS:
        raise ValidationError({"client": "admin, director yoki driver."})
    # Cookie bilan ishlovchi so'rovlar uchun CSRF himoyasi: maxsus header CORS preflight talab qiladi.
    if client != "driver" and request.headers.get("X-Logix") != "1":
        raise PermissionDenied("CSRF tekshiruvi.")
    return client


def allowed(user, client):
    return user.is_active and user.role in CLIENTS[client] and (user.company is None or user.company.is_active)


def token_response(user, client):
    refresh = RefreshToken.for_user(user)
    data = {"access": str(refresh.access_token), "user": profile(user)}
    if client == "driver":
        return Response({**data, "refresh": str(refresh)})
    response = Response(data)
    response.set_cookie(f"refresh_{client}", str(refresh), httponly=True, secure=not settings.DEBUG,
                        samesite="Lax", path="/api/v1/auth/",
                        max_age=int(settings.SIMPLE_JWT["REFRESH_TOKEN_LIFETIME"].total_seconds()))
    return response


def public(view):
    return api_view(["POST"])(authentication_classes([])(permission_classes([AllowAny])(view)))


def read_refresh(request, client):
    raw = request.data.get("refresh") if client == "driver" else request.COOKIES.get(f"refresh_{client}")
    if not raw:
        raise AuthenticationFailed("Sessiya topilmadi.")
    try:
        token = RefreshToken(raw)
        user = User.objects.get(pk=token["user_id"])
    except (TokenError, User.DoesNotExist, KeyError):
        raise AuthenticationFailed("Sessiya yaroqsiz.")
    if token.get("hash_password") != get_md5_hash_password(user.password):
        raise AuthenticationFailed("Parol o'zgargan.")
    return token, user


@public
@throttle_classes([IPThrottle, EmailThrottle])
def login(request):
    client = client_of(request)
    if client == "driver-web":
        raise ValidationError({"client": "Bu panelga email kodi bilan kiriladi."})
    user = authenticate(email=str(request.data.get("email", "")).strip().lower(), password=request.data.get("password"))
    if not user or not allowed(user, client):
        return Response({"error": {"code": 401, "message": "Email yoki parol noto'g'ri."}}, status=401)
    audit(user, "login")
    return token_response(user, client)


@public
def refresh(request):
    client = client_of(request)
    with transaction.atomic():
        token, user = read_refresh(request, client)
        if not allowed(user, client):
            raise AuthenticationFailed("Ruxsat yo'q.")
        token.blacklist()
        return token_response(user, client)


@public
def logout(request):
    client = client_of(request)
    try:
        token, user = read_refresh(request, client)
        token.blacklist()
        audit(user, "logout")
    except AuthenticationFailed:
        pass
    response = Response(status=204)
    response.delete_cookie(f"refresh_{client}", path="/api/v1/auth/")
    return response


@api_view(["GET"])
def me(request):
    return Response(profile(request.user))


@api_view(["POST"])
def logout_all(request):
    revoke_all(request.user)
    audit(request.user, "logout_all")
    return Response(status=204)


def set_password(user, password):
    try:
        validate_password(password or "", user)
    except DjangoError as error:
        raise ValidationError({"password": error.messages})
    if not password:
        raise ValidationError({"password": "Majburiy."})
    user.set_password(password)
    user.email_verified = True
    user.save()
    revoke_all(user)
    TelegramLink.objects.filter(user=user).delete()


@api_view(["POST"])
@throttle_classes([IPThrottle])
def change_password(request):
    if not request.user.check_password(request.data.get("old_password", "")):
        raise ValidationError({"old_password": "Noto'g'ri."})
    set_password(request.user, request.data.get("password"))
    audit(request.user, "password_change")
    return Response(status=204)


def send_link(user):
    base = settings.PANEL_URLS["admin" if user.role == "SUPER_ADMIN" else "director"]
    uid = urlsafe_base64_encode(force_bytes(user.pk))
    link = f"{base}/reset-password?uid={uid}&token={default_token_generator.make_token(user)}"
    send_mail("LOGIX: parol o'rnatish", f"Parol o'rnatish uchun: {link}", None, [user.email])


@public
@throttle_classes([IPThrottle, EmailThrottle])
def reset_request(request):
    user = User.objects.filter(email=str(request.data.get("email", "")).strip().lower(), is_active=True).first()
    if user:
        send_link(user)
    return Response(status=204)  # email mavjudligi oshkor qilinmaydi


@public
@throttle_classes([IPThrottle])
def reset_confirm(request):
    try:
        user = User.objects.get(pk=urlsafe_base64_decode(str(request.data.get("uid", ""))).decode(), is_active=True)
    except (ValueError, User.DoesNotExist):
        user = None
    if not user or not default_token_generator.check_token(user, str(request.data.get("token", ""))):
        raise ValidationError({"token": "Havola yaroqsiz yoki muddati o'tgan."})
    set_password(user, request.data.get("password"))
    audit(user, "password_reset")
    return Response(status=204)


class VerifyTokens(PasswordResetTokenGenerator):
    key_salt = "logix.email.verify"

    def _make_hash_value(self, user, timestamp):
        return f"{user.pk}{user.email}{user.email_verified}{timestamp}"


verify_tokens = VerifyTokens()


@api_view(["POST"])
@throttle_classes([IPThrottle])
def verify_request(request):
    user = request.user
    if not user.email_verified:
        base = settings.PANEL_URLS["admin" if user.role == "SUPER_ADMIN" else "director"]
        uid = urlsafe_base64_encode(force_bytes(user.pk))
        send_mail("LOGIX: emailni tasdiqlash", f"Tasdiqlash: {base}/verify-email?uid={uid}&token={verify_tokens.make_token(user)}",
                  None, [user.email])
    return Response(status=204)


@public
@throttle_classes([IPThrottle])
def verify_confirm(request):
    try:
        user = User.objects.get(pk=urlsafe_base64_decode(str(request.data.get("uid", ""))).decode(), is_active=True)
    except (ValueError, User.DoesNotExist):
        user = None
    if not user or not verify_tokens.check_token(user, str(request.data.get("token", ""))):
        raise ValidationError({"token": "Havola yaroqsiz yoki muddati o'tgan."})
    user.email_verified = True
    user.save(update_fields=["email_verified", "updated_at"])
    audit(user, "email_verify")
    return Response(status=204)


def active_sessions(user):
    return OutstandingToken.objects.filter(user=user, blacklistedtoken__isnull=True, expires_at__gt=timezone.now())


@api_view(["GET"])
def sessions(request):
    rows = active_sessions(request.user).order_by("-created_at")
    return Response([{"id": t.pk, "created_at": t.created_at, "expires_at": t.expires_at} for t in rows])


@api_view(["DELETE"])
def session_delete(request, pk):
    token = get_object_or_404(active_sessions(request.user), pk=pk)
    BlacklistedToken.objects.get_or_create(token=token)
    audit(request.user, "session_revoke")
    return Response(status=204)


class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ["id", "email", "full_name", "role", "company", "is_active", "email_verified"]
        read_only_fields = ["email_verified"]

    def validate_email(self, value):
        return value.strip().lower()

    def validate(self, data):
        actor = self.context["request"].user
        if self.instance and {"email", "role", "company"} & set(self.initial_data):
            raise ValidationError("email, role va company o'zgartirilmaydi.")
        if actor.role == "DIRECTOR":
            if not self.instance:
                if data.get("role") not in ("DISPATCHER", "DRIVER", "CUSTOMER"):
                    raise ValidationError({"role": "Bu rolni yarata olmaysiz."})
                data["company"] = actor.company
            elif self.instance.role in ("DIRECTOR", "SUPER_ADMIN"):
                raise PermissionDenied("Ruxsat yo'q.")
        elif not self.instance and data.get("role") != "SUPER_ADMIN" and not data.get("company"):
            raise ValidationError({"company": "Kompaniya majburiy."})
        return data


class UserViewSet(viewsets.ModelViewSet):
    """Ro'yxatdan o'tish faqat taklif orqali: foydalanuvchi emaildagi havolada parol o'rnatadi."""

    serializer_class = UserSerializer
    permission_classes = [RolePermission]
    read_roles = write_roles = ("DIRECTOR",)
    search_fields = ["email", "full_name"]
    http_method_names = ["get", "post", "patch", "head", "options"]

    def get_queryset(self):
        actor = self.request.user
        qs = User.objects.order_by("-id")
        role = self.request.query_params.get("role")
        if role:
            qs = qs.filter(role=role)
        return qs if actor.role == "SUPER_ADMIN" else qs.filter(company_id=actor.company_id)

    @transaction.atomic
    def perform_create(self, serializer):
        user = serializer.save(is_active=True)
        user.set_password(get_random_string(40))
        user.save()
        audit(self.request.user, "create", user)
        transaction.on_commit(lambda: send_link(user))

    @transaction.atomic
    def perform_update(self, serializer):
        user = serializer.save()
        if not user.is_active:
            revoke_all(user)
        audit(self.request.user, "update", user)
