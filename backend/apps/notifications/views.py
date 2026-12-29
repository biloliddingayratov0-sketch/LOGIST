from django.db import transaction
from rest_framework import mixins, serializers, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.response import Response
from apps.accounts.models import User
from apps.audit.models import AuditLog
from .models import Notification
from .services import notify


class NotificationSerializer(serializers.ModelSerializer):
    class Meta:
        model = Notification
        fields = ["id", "user", "message", "is_read", "created_at"]
        read_only_fields = ["user", "message"]


class NotificationViewSet(mixins.ListModelMixin, mixins.UpdateModelMixin, viewsets.GenericViewSet):
    serializer_class = NotificationSerializer
    http_method_names = ["get", "post", "patch", "head", "options"]

    def get_queryset(self):
        user = self.request.user
        other = self.request.query_params.get("user", "")
        # Super admin boshqa foydalanuvchinikini faqat o'qiy oladi.
        if other.isdigit() and self.action == "list" and user.role == "SUPER_ADMIN":
            return Notification.objects.filter(user_id=other)
        return Notification.objects.filter(user=user)

    @action(detail=False, url_path="unread-count")
    def unread_count(self, request):
        return Response({"count": self.get_queryset().filter(is_read=False).count()})

    @action(detail=False, methods=["post"], url_path="read-all")
    def read_all(self, request):
        self.get_queryset().filter(is_read=False).update(is_read=True)
        return Response(status=204)

    @action(detail=False, methods=["post"])
    @transaction.atomic
    def broadcast(self, request):
        """Tizim xabari: super admin hammaga yoki bitta kompaniyaga."""
        if request.user.role != "SUPER_ADMIN":
            raise PermissionDenied()
        message = str(request.data.get("message", "")).strip()
        company = str(request.data.get("company", ""))
        if not message or len(message) > 300 or (company and not company.isdigit()):
            raise ValidationError({"message": "1-300 belgi; company butun son."})
        users = User.objects.filter(is_active=True, company__isnull=False)
        if company:
            users = users.filter(company_id=company)
        for user in users:
            notify(user, user.company_id, message)
        AuditLog.objects.create(user=request.user, action="broadcast", entity="Notification", entity_id=len(users))
        return Response({"sent": len(users)})
