import secrets

from django.db import transaction
from django.utils import timezone
from rest_framework import mixins, permissions, serializers, viewsets

from apps.notifications.services import notify_office
from apps.orders.models import Order
from apps.orders.services import set_status


class CustomerOrderSerializer(serializers.ModelSerializer):
    history = serializers.SerializerMethodField()

    class Meta:
        model = Order
        fields = ["id", "number", "status", "price", "cargo_description", "weight_kg", "pickup_address",
                  "destination_address", "deadline", "contact_phone", "pickup_lat", "pickup_lng",
                  "destination_lat", "destination_lng", "history"]
        read_only_fields = ["number", "status", "price"]
        extra_kwargs = {"cargo_description": {"required": True, "allow_blank": False},
                        "contact_phone": {"required": True, "allow_blank": False},
                        "weight_kg": {"min_value": 1, "max_value": 100000}}

    def get_history(self, order):
        return [{"status": h.status, "at": h.created_at} for h in order.history.all()]

    def validate_deadline(self, value):
        if value and value < timezone.now():
            raise serializers.ValidationError("Sana o'tib ketgan.")
        return value


class IsCustomer(permissions.BasePermission):
    def has_permission(self, request, view):
        user = request.user
        return user.is_authenticated and user.role == "CUSTOMER" and bool(user.company and user.company.is_active)


class CustomerOrderViewSet(mixins.ListModelMixin, mixins.RetrieveModelMixin, mixins.CreateModelMixin, viewsets.GenericViewSet):
    serializer_class = CustomerOrderSerializer
    permission_classes = [IsCustomer]
    search_fields = []

    def get_queryset(self):
        qs = Order.objects.filter(customer=self.request.user, is_archived=False).prefetch_related("history").order_by("-id")
        number = self.request.query_params.get("number")
        return qs.filter(number__iexact=number) if number else qs

    @transaction.atomic
    def perform_create(self, serializer):
        user = self.request.user
        if Order.objects.filter(customer=user, status__in=["NEW", "PENDING"]).count() >= 10:
            raise serializers.ValidationError({"order": "Kutilayotgan buyurtmalar juda ko'p."})
        order = serializer.save(company=user.company, customer=user, customer_name=user.full_name or user.phone,
                                number=f"TG-{secrets.token_hex(4).upper()}")
        set_status(order, "NEW", user)
        notify_office(user.company_id, f"Yangi mijoz buyurtmasi: {order.number}")
