from apps.core.base import TenantSerializer
from .models import ServiceRecord, Vehicle, VehicleDocument


class VehicleSerializer(TenantSerializer):
    class Meta:
        model = Vehicle
        exclude = ["is_archived"]
        extra_kwargs = {"company": {"required": False}}


class VehicleDocumentSerializer(TenantSerializer):
    class Meta:
        model = VehicleDocument
        exclude = ["is_archived"]
        extra_kwargs = {"company": {"required": False}}


class ServiceRecordSerializer(TenantSerializer):
    class Meta:
        model = ServiceRecord
        exclude = ["is_archived"]
        extra_kwargs = {"company": {"required": False}}
