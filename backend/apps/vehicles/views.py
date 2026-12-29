from apps.core.base import OFFICE, TenantViewSet
from .models import ServiceRecord, Vehicle, VehicleDocument
from .serializers import ServiceRecordSerializer, VehicleSerializer, VehicleDocumentSerializer


class VehicleViewSet(TenantViewSet):
    queryset = Vehicle.objects.all()
    serializer_class = VehicleSerializer
    search_fields = ["plate_number", "model"]


class VehicleDocumentViewSet(TenantViewSet):
    queryset = VehicleDocument.objects.select_related("vehicle")
    serializer_class = VehicleDocumentSerializer


class ServiceRecordViewSet(TenantViewSet):
    queryset = ServiceRecord.objects.select_related("vehicle")
    serializer_class = ServiceRecordSerializer
