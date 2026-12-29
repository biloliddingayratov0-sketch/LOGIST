from apps.core.base import OFFICE, TenantViewSet
from .models import DriverProfile
from .serializers import DriverProfileSerializer


class DriverProfileViewSet(TenantViewSet):
    queryset = DriverProfile.objects.select_related("user")
    serializer_class = DriverProfileSerializer
    search_fields = ["license_number", "phone"]
    read_roles = OFFICE + ("DRIVER",)
    driver_path = "user"
