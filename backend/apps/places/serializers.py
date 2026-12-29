from apps.core.base import TenantSerializer
from .models import Place


class PlaceSerializer(TenantSerializer):
    class Meta:
        model = Place
        exclude = ["is_archived"]
        extra_kwargs = {"company": {"required": False}}
