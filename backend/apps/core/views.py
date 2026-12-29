import redis
from django.conf import settings
from django.db import connection
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny
from rest_framework.response import Response


def check_database():
    with connection.cursor() as cursor:
        cursor.execute("SELECT 1")


def check_redis():
    if settings.LOCAL_MODE:
        return  # lokal rejimda Redis ishlatilmaydi
    redis.from_url(settings.REDIS_URL, socket_connect_timeout=2).ping()


@api_view(["GET"])
@permission_classes([AllowAny])
def health(request):
    result = {}
    for name, check in (("database", check_database), ("redis", check_redis)):
        try:
            check()
            result[name] = "ok"
        except Exception:
            result[name] = "error"
    ok = all(value == "ok" for value in result.values())
    return Response({"status": "ok" if ok else "degraded", **result}, status=200 if ok else 503)
