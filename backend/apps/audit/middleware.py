import logging

from .models import ErrorLog


class ErrorLogMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        return self.get_response(request)

    def process_exception(self, request, exception):
        try:
            ErrorLog.objects.create(method=request.method, path=request.path[:300], error=type(exception).__name__,
                                    user_id_ref=getattr(getattr(request, "user", None), "pk", None))
        except Exception:
            logging.getLogger(__name__).exception("Xato jurnalga yozilmadi")
