from rest_framework import serializers
from apps.core.base import TenantSerializer
from .models import Order


class OrderSerializer(TenantSerializer):
    history = serializers.SerializerMethodField()

    def get_history(self, order):
        return [{"status": h.status, "at": h.created_at} for h in order.history.all()]

    class Meta:
        model = Order
        exclude = ["is_archived"]
        extra_kwargs = {"company": {"required": False}}
        read_only_fields = ["status", "customer"]
