from apps.core.base import TenantSerializer
from .models import Payment, Expense


class PaymentSerializer(TenantSerializer):
    class Meta:
        model = Payment
        exclude = ["is_archived"]
        extra_kwargs = {"company": {"required": False}}


class ExpenseSerializer(TenantSerializer):
    class Meta:
        model = Expense
        exclude = ["is_archived"]
        extra_kwargs = {"company": {"required": False}}
