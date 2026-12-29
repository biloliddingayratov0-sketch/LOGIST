from django.db import IntegrityError
from rest_framework.response import Response
from rest_framework.views import exception_handler


def handler(exc, context):
    if isinstance(exc, IntegrityError):
        return Response({"error": {"code": "conflict", "message": "Takroriy yoki band yozuv."}}, status=409)
    response = exception_handler(exc, context)
    if response is not None:
        response.data = {"error": {"code": response.status_code, "fields": response.data}}
    return response
