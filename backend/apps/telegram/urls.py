from django.urls import path
from rest_framework.routers import SimpleRouter
from . import views
from .customer import CustomerOrderViewSet

router = SimpleRouter()
router.register("my-orders", CustomerOrderViewSet, basename="my-order")
names = ("code", "link", "token", "unlink", "outbox", "companies", "register", "support")
urlpatterns = router.urls + [path(f"telegram/{name}/", getattr(views, name)) for name in names]
