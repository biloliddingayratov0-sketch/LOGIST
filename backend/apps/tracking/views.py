from django.db import transaction
from django.db.models import OuterRef, Subquery
from rest_framework.decorators import action
from rest_framework.exceptions import PermissionDenied
from rest_framework.response import Response
from apps.core.base import OFFICE, TenantViewSet
from apps.notifications.services import publish
from .models import GPSLocation
from .serializers import GPSLocationSerializer

ACTIVE = ("PICKED_UP", "IN_TRANSIT")


class GPSLocationViewSet(TenantViewSet):
    queryset = GPSLocation.objects.select_related("delivery")
    serializer_class = GPSLocationSerializer
    read_roles = OFFICE + ("DRIVER",)
    driver_path = "delivery__driver__user"
    write_roles = ("DRIVER",)
    http_method_names = ["get", "post", "head", "options"]

    def get_queryset(self):
        qs = super().get_queryset()
        delivery = self.request.query_params.get("delivery", "")
        return qs.filter(delivery_id=delivery).order_by("-recorded_at") if delivery.isdigit() else qs

    @transaction.atomic
    def perform_create(self, serializer):
        point = serializer.save()  # GPS nuqtalari audit logga yozilmaydi (juda ko'p)
        publish(point.company_id, {"type": "location", "delivery": point.delivery_id})

    @action(detail=False)
    def live(self, request):
        if request.user.role == "DRIVER":
            raise PermissionDenied("Faqat ofis xodimlari uchun.")
        points = (self.get_queryset().filter(delivery__status__in=ACTIVE)
                  .select_related("delivery__order", "delivery__vehicle")
                  .order_by("delivery_id", "-recorded_at"))
        # Har yetkazishning oxirgi nuqtasi (SQLite da ham ishlaydi).
        newest = GPSLocation.objects.filter(delivery=OuterRef("delivery")).order_by("-recorded_at", "-id")
        points = points.filter(pk=Subquery(newest.values("pk")[:1]))
        return Response([{
            "delivery": p.delivery_id, "order": p.delivery.order.number, "vehicle": p.delivery.vehicle.plate_number,
            "status": p.delivery.status, "latitude": p.latitude, "longitude": p.longitude, "recorded_at": p.recorded_at,
            "pickup": [p.delivery.order.pickup_lat, p.delivery.order.pickup_lng],
            "destination": [p.delivery.order.destination_lat, p.delivery.order.destination_lng],
        } for p in points])
