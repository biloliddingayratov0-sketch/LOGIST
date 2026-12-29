from django.db import models, transaction
from rest_framework import permissions, serializers, viewsets

OFFICE = ("DIRECTOR", "DISPATCHER")


class TenantModel(models.Model):
    company = models.ForeignKey("companies.Company", models.PROTECT)
    is_archived = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        abstract = True
        ordering = ["-id"]


class RolePermission(permissions.BasePermission):
    def has_permission(self, request, view):
        user = request.user
        if not user.is_authenticated:
            return False
        if user.role == "SUPER_ADMIN":
            return True
        roles = view.read_roles if request.method in permissions.SAFE_METHODS else view.write_roles
        return user.role in roles and user.company_id is not None and user.company.is_active


class TenantSerializer(serializers.ModelSerializer):
    # Unikallikni baza tekshiradi (409); DRF validatori company ni majburiy qilib qo'yadi.
    def get_validators(self):
        return []

    def get_fields(self):
        fields = super().get_fields()
        if "company" in fields:
            fields["company"].required = False
        return fields

    def to_representation(self, instance):
        data = super().to_representation(instance)
        for name in ("order", "driver", "vehicle", "user"):  # jadvalda ID o'rniga nom
            if name in data and data[name]:
                related = getattr(instance, name)
                for attr in ("number", "plate_number", "license_number", "email"):
                    if hasattr(related, attr):
                        data[f"{name}_label"] = getattr(related, attr)
                        break
        return data

    def validate(self, data):
        user = self.context["request"].user
        if self.instance:
            company = self.instance.company
        else:
            company = data.get("company") if user.role == "SUPER_ADMIN" else user.company
        if company is None:
            raise serializers.ValidationError({"company": "Kompaniya majburiy."})
        for name, value in data.items():
            if name != "company" and getattr(value, "company_id", company.pk) != company.pk:
                raise serializers.ValidationError({name: "Boshqa kompaniyaga tegishli."})
        data["company"] = company
        return data


class TenantViewSet(viewsets.ModelViewSet):
    permission_classes = [RolePermission]
    read_roles = write_roles = OFFICE
    driver_path = None  # DRIVER faqat shu yo'l bo'yicha o'ziga tegishlisini ko'radi

    def get_queryset(self):
        user = self.request.user
        qs = self.queryset.filter(is_archived=False)
        if user.role != "SUPER_ADMIN":
            qs = qs.filter(company_id=user.company_id)
        if user.role == "DRIVER":
            qs = qs.filter(**{self.driver_path: user})
        status = self.request.query_params.get("status")
        if status and hasattr(qs.model, "Status"):
            qs = qs.filter(status=status)
        return qs

    def audit(self, action, obj):
        from apps.audit.models import AuditLog
        AuditLog.objects.create(user=self.request.user, company_id=obj.company_id, action=action,
                                entity=type(obj).__name__, entity_id=obj.pk)

    @transaction.atomic
    def perform_create(self, serializer):
        self.audit("create", serializer.save())

    @transaction.atomic
    def perform_update(self, serializer):
        self.audit("update", serializer.save())

    @transaction.atomic
    def perform_destroy(self, obj):
        obj.is_archived = True
        obj.save(update_fields=["is_archived", "updated_at"])
        self.audit("archive", obj)
