from apps.core.base import OFFICE, TenantViewSet
from .models import Route
from .serializers import RouteSerializer


class RouteViewSet(TenantViewSet):
    queryset = Route.objects.select_related("delivery")
    serializer_class = RouteSerializer
    read_roles = OFFICE + ("DRIVER",)
    driver_path = "delivery__driver__user"
