from apps.core.base import OFFICE, TenantViewSet
from .models import Place
from .serializers import PlaceSerializer


class PlaceViewSet(TenantViewSet):
    queryset = Place.objects.all()
    serializer_class = PlaceSerializer
    search_fields = ["name"]
    read_roles = OFFICE + ("DRIVER",)

    def get_queryset(self):
        # Joylar kompaniyaning barcha haydovchilariga umumiy.
        qs = self.queryset.filter(is_archived=False)
        user = self.request.user
        return qs if user.role == "SUPER_ADMIN" else qs.filter(company_id=user.company_id)
