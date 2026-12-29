from rest_framework.decorators import action
from rest_framework.exceptions import ValidationError
from rest_framework.response import Response
from apps.core.base import OFFICE, TenantViewSet
from . import services
from .here import truck_route
from .models import Delivery
from .serializers import DeliverySerializer


class DeliveryViewSet(TenantViewSet):
    queryset = Delivery.objects.select_related("order", "driver__user", "vehicle").prefetch_related("history")
    serializer_class = DeliverySerializer
    read_roles = OFFICE + ("DRIVER",)
    driver_path = "driver__user"
    http_method_names = ["get", "post", "head", "options"]

    @property
    def write_roles(self):
        return OFFICE + ("DRIVER",) if self.action in ("set_status", "reject", "accept") else OFFICE

    def get_queryset(self):
        qs = super().get_queryset()
        driver = self.request.query_params.get("driver", "")
        return qs.filter(driver_id=driver) if driver.isdigit() else qs

    def perform_create(self, serializer):
        self.audit("create", services.assign(serializer, self.request.user))

    @action(detail=True, methods=["post"], url_path="status")
    def set_status(self, request, pk=None):
        delivery = services.change_status(self.get_object(), request.data.get("status"), request.user)
        self.audit("status", delivery)
        return Response(self.get_serializer(self.get_queryset().get(pk=delivery.pk)).data)

    @action(detail=True, methods=["post"])
    def reject(self, request, pk=None):
        reason = str(request.data.get("reason", "")).strip()[:200]
        delivery = services.reject(self.get_object(), reason, request.user)
        self.audit("status", delivery)
        return Response(self.get_serializer(self.get_queryset().get(pk=delivery.pk)).data)

    @action(detail=True, methods=["post"])
    def accept(self, request, pk=None):
        delivery = services.accept(self.get_object(), request.user)
        self.audit("status", delivery)
        return Response(self.get_serializer(self.get_queryset().get(pk=delivery.pk)).data)

    @action(detail=True, methods=["get"])
    def route(self, request, pk=None):
        delivery = self.get_object()
        order = delivery.order
        lat, lng = ((order.pickup_lat, order.pickup_lng) if delivery.status == "ASSIGNED"
                    else (order.destination_lat, order.destination_lng))
        try:
            here = float(request.query_params["lat"]), float(request.query_params["lng"])
        except (KeyError, ValueError):
            raise ValidationError({"route": "Joylashuv yuborilmadi."})
        if lat is None or lng is None:
            raise ValidationError({"route": "Buyurtmada koordinata kiritilmagan."})
        return Response(truck_route(delivery.vehicle, f"{here[0]},{here[1]}", f"{lat},{lng}"))
