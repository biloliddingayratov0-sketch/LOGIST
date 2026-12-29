from apps.core.base import TenantSerializer
from .models import Route


class RouteSerializer(TenantSerializer):
    class Meta:
        model = Route
        exclude = ["is_archived"]
        extra_kwargs = {"company": {"required": False}}
