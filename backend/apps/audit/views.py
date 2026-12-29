from rest_framework import serializers, viewsets
from apps.core.base import RolePermission
from .models import AuditLog, ErrorLog


class AuditSerializer(serializers.ModelSerializer):
    class Meta:
        model = AuditLog
        fields = "__all__"


class AuditViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = AuditSerializer
    permission_classes = [RolePermission]
    read_roles = ("DIRECTOR",)
    write_roles = ()

    def get_queryset(self):
        user = self.request.user
        qs = AuditLog.objects.all()
        return qs if user.role == "SUPER_ADMIN" else qs.filter(company_id=user.company_id)


class ErrorSerializer(serializers.ModelSerializer):
    class Meta:
        model = ErrorLog
        fields = "__all__"


class ErrorLogViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = ErrorLog.objects.all()
    serializer_class = ErrorSerializer
    permission_classes = [RolePermission]
    read_roles = write_roles = ()  # faqat SUPER_ADMIN
