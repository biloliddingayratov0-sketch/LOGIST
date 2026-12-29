from rest_framework import serializers
from apps.core.base import TenantSerializer
from .models import GPSLocation


class GPSLocationSerializer(TenantSerializer):
    class Meta:
        model = GPSLocation
        exclude = ["is_archived"]
        extra_kwargs = {"company": {"required": False}}

    def validate(self, data):
        delivery = data["delivery"]
        user = self.context["request"].user
        if user.role == "DRIVER" and delivery.driver.user_id != user.pk:
            raise serializers.ValidationError({"delivery": "Bu sizga biriktirilmagan."})
        if delivery.status not in ("PICKED_UP", "IN_TRANSIT"):
            raise serializers.ValidationError({"delivery": "Yetkazish faol emas."})
        return super().validate(data)
