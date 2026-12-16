from rest_framework import serializers
from accounts.models import User
from billing.models import SubscriberWallet
from .services import record_payment , record_expense
from .models import Payment , TreasuryTransaction


class PaymentListSerializer(serializers.ModelSerializer):
    subscriber_id = serializers.IntegerField(source="wallet.subscriber.id", read_only=True)
    subscriber_name = serializers.CharField(source="wallet.subscriber.full_name", read_only=True)
    recorded_by_name = serializers.CharField(source="recorded_by.full_name", read_only=True, default=None)

    class Meta:
        model = Payment
        fields = [
            "id",
            "subscriber_id",
            "subscriber_name",
            "amount",
            "notes",
            "recorded_by_name",
            "paid_at",
        ]



class PaymentCreateSerializer(serializers.Serializer):
    subscriber_id = serializers.IntegerField(write_only=True)
    amount = serializers.DecimalField(max_digits=12, decimal_places=2)
    notes = serializers.CharField(required=False, allow_blank=True, default="")

    payment_id = serializers.IntegerField(read_only=True)
    new_wallet_balance = serializers.DecimalField(max_digits=12, decimal_places=2, read_only=True)
    treasury_transaction_id = serializers.IntegerField(read_only=True)

    def validate_subscriber_id(self, value):
        try:
            subscriber = User.objects.get(pk=value, role=User.Role.SUBSCRIBER)
        except User.DoesNotExist:
            raise serializers.ValidationError("الساكن المحدد غير موجود.")

        try:
            wallet = subscriber.wallet
        except SubscriberWallet.DoesNotExist:
            raise serializers.ValidationError("هذا الساكن لا يملك محفظة مالية.")

        self.context["target_wallet"] = wallet
        return value

    def create(self, validated_data):
        request = self.context.get("request")
        recorded_by = request.user if request and request.user.is_authenticated else None
        wallet = self.context["target_wallet"]

        try:
            result = record_payment(
                wallet=wallet,
                amount=validated_data["amount"],
                notes=validated_data.get("notes", ""),
                recorded_by=recorded_by,
            )
        except ValueError as exc:
            raise serializers.ValidationError({"detail": str(exc)})

        return {
            "payment_id": result["payment"].id,
            "amount": result["payment"].amount,
            "notes": result["payment"].notes,
            "new_wallet_balance": result["wallet"].balance,
            "treasury_transaction_id": result["treasury_transaction"].id,
        }




class ExpenseCreateSerializer(serializers.Serializer):
    amount = serializers.DecimalField(max_digits=12, decimal_places=2)
    category = serializers.ChoiceField(
        choices=TreasuryTransaction.ExpenseCategory.choices,
        required=False,
        default=TreasuryTransaction.ExpenseCategory.OTHER,
    )
    description = serializers.CharField(required=False, allow_blank=True, default="")
    notes = serializers.CharField(required=False, allow_blank=True, default="")

    transaction_id = serializers.IntegerField(read_only=True)
    transaction_type = serializers.CharField(read_only=True)
    category_display = serializers.CharField(read_only=True)
    created_at = serializers.DateTimeField(read_only=True)

    def create(self, validated_data):
        request = self.context.get("request")
        recorded_by = request.user if request and request.user.is_authenticated else None

        try:
            treasury_tx = record_expense(
                amount=validated_data["amount"],
                category=validated_data.get("category", TreasuryTransaction.ExpenseCategory.OTHER),
                description=validated_data.get("description", ""),
                notes=validated_data.get("notes", ""),
                recorded_by=recorded_by,
            )
        except ValueError as exc:
            raise serializers.ValidationError({"detail": str(exc)})

        return {
            "transaction_id": treasury_tx.id,
            "transaction_type": treasury_tx.transaction_type,
            "amount": treasury_tx.amount,
            "category": treasury_tx.category,
            "category_display": treasury_tx.get_category_display(),
            "description": treasury_tx.description,
            "notes": treasury_tx.notes,
            "created_at": treasury_tx.created_at,
        }




class TreasuryTransactionSerializer(serializers.ModelSerializer):
    transaction_type_display = serializers.CharField(
        source="get_transaction_type_display", read_only=True
    )
    category_display = serializers.CharField(source="get_category_display", read_only=True)
    recorded_by_name = serializers.CharField(
        source="recorded_by.full_name", read_only=True, default=None
    )

    class Meta:
        model = TreasuryTransaction
        fields = [
            "id",
            "transaction_type",
            "transaction_type_display",
            "category",
            "category_display",
            "amount",
            "description",
            "notes",
            "recorded_by_name",
            "created_at",
        ]