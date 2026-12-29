from rest_framework import serializers
from apps.core.base import TenantSerializer
from .models import Delivery, DeliveryStatusHistory


class HistorySerializer(serializers.ModelSerializer):
    class Meta:
        model = DeliveryStatusHistory
        fields = ["status", "changed_by", "created_at"]


class DeliverySerializer(TenantSerializer):
    history = HistorySerializer(many=True, read_only=True)
    order_detail = serializers.SerializerMethodField()

    def get_order_detail(self, delivery):
        fields = ("number", "customer_name", "pickup_address", "destination_address", "weight_kg",
                  "cargo_description", "deadline")
        return {name: getattr(delivery.order, name) for name in fields}

    class Meta:
        model = Delivery
        exclude = ["is_archived"]
        read_only_fields = ["accepted_at", "status"]
        extra_kwargs = {"company": {"required": False}}
