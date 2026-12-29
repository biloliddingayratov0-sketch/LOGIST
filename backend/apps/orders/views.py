from django.db import transaction
from rest_framework.decorators import action
from rest_framework.exceptions import ValidationError
from rest_framework.response import Response
from apps.core.base import TenantViewSet
from . import services
from .models import Order
from .recommend import recommend
from .serializers import OrderSerializer


class OrderViewSet(TenantViewSet):
    queryset = Order.objects.prefetch_related("history")
    serializer_class = OrderSerializer
    search_fields = ["number", "customer_name"]

    @transaction.atomic
    def perform_create(self, serializer):
        order = serializer.save()
        services.set_status(order, "NEW", self.request.user)
        self.audit("create", order)

    def perform_update(self, serializer):
        if serializer.instance.status not in services.EDITABLE:
            raise ValidationError({"status": "Biriktirilgan yoki yopilgan buyurtma tahrirlanmaydi."})
        super().perform_update(serializer)

    def perform_destroy(self, order):
        if order.status in ("ASSIGNED", "PICKUP", "IN_TRANSIT"):
            raise ValidationError({"status": "Faol buyurtma arxivlanmaydi."})
        super().perform_destroy(order)

    @action(detail=True, methods=["post"], url_path="status")
    def set_status(self, request, pk=None):
        order = services.change_manually(self.get_object(), request.data.get("status"), request.user)
        self.audit("status", order)
        return Response(self.get_serializer(self.get_queryset().get(pk=order.pk)).data)

    @action(detail=True, methods=["get"])
    def recommendations(self, request, pk=None):
        return Response(recommend(self.get_object()))
