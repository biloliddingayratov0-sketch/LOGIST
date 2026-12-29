from django.db import transaction
from rest_framework import permissions, serializers, viewsets
from apps.audit.models import AuditLog
from .models import Company


class CompanySerializer(serializers.ModelSerializer):
    class Meta:
        model = Company
        fields = "__all__"

    def get_fields(self):
        fields = super().get_fields()
        if self.context["request"].user.role != "SUPER_ADMIN":
            fields["is_active"].read_only = True
        return fields


class CompanyPermission(permissions.BasePermission):
    def has_permission(self, request, view):
        role = getattr(request.user, "role", None)
        if role == "SUPER_ADMIN":
            return True
        if role == "DIRECTOR":
            return request.method in permissions.SAFE_METHODS or request.method == "PATCH"
        return role == "DISPATCHER" and request.method in permissions.SAFE_METHODS


class CompanyViewSet(viewsets.ModelViewSet):
    serializer_class = CompanySerializer
    permission_classes = [CompanyPermission]
    search_fields = ["name"]
    http_method_names = ["get", "post", "patch", "head", "options"]

    def audit(self, action, company):
        AuditLog.objects.create(user=self.request.user, company=company, action=action, entity="Company", entity_id=company.pk)

    @transaction.atomic
    def perform_create(self, serializer):
        self.audit("create", serializer.save(is_active=True))

    @transaction.atomic
    def perform_update(self, serializer):
        self.audit("update", serializer.save())

    def get_queryset(self):
        user = self.request.user
        qs = Company.objects.all()
        return qs if user.role == "SUPER_ADMIN" else qs.filter(pk=user.company_id)
