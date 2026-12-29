from rest_framework import serializers
from apps.core.base import TenantSerializer
from .models import DriverProfile


class DriverProfileSerializer(TenantSerializer):
    class Meta:
        model = DriverProfile
        exclude = ["is_archived"]
        extra_kwargs = {"company": {"required": False}}

    def validate_user(self, user):
        if user.role != "DRIVER" or user.company_id is None:
            raise serializers.ValidationError("Foydalanuvchi kompaniya haydovchisi emas.")
        return user

    def create(self, validated_data):
        return super().create({**validated_data, "is_active": True})
