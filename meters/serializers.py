from rest_framework import serializers
from accounts.models import User
from .models import ConsumptionRecord, PricingConfig, WaterMeter
from .services import record_consumption

class PricingConfigSerializer(serializers.ModelSerializer):
    class Meta:
        model = PricingConfig
        fields = ["id", "default_cup_price", "updated_at"]
        read_only_fields = ["id", "updated_at"]

class ConsumptionRecordSerializer(serializers.ModelSerializer):
    subscriber_id = serializers.IntegerField(source="meter.subscriber.id", read_only=True)
    subscriber_name = serializers.CharField(source="meter.subscriber.full_name", read_only=True)
    meter_number = serializers.CharField(source="meter.meter_number", read_only=True)
    entry_type_display = serializers.CharField(source="get_entry_type_display", read_only=True)

    class Meta:
        model = ConsumptionRecord
        fields = [
            "id",
            "subscriber_id",
            "subscriber_name",
            "meter_number",
            "entry_type",
            "entry_type_display",
            "previous_reading",
            "current_reading",
            "consumption_amount",
            "unit_price_at_entry",
            "total_cost",
            "notes",
            "created_at",
        ]

class ConsumptionCreateSerializer(serializers.Serializer):
    subscriber_id = serializers.IntegerField(write_only=True)
    entry_type = serializers.ChoiceField(choices=ConsumptionRecord.EntryType.choices)
    current_reading = serializers.DecimalField(max_digits=12, decimal_places=3, required=False, allow_null=True)
    estimated_amount = serializers.DecimalField(max_digits=12, decimal_places=3, required=False, allow_null=True)
    custom_unit_price = serializers.DecimalField(max_digits=10, decimal_places=2, required=False, allow_null=True)
    notes = serializers.CharField(required=False, allow_blank=True, default="")

    # حقول للإخراج فقط في الاستجابة
    record_id = serializers.IntegerField(read_only=True)
    consumption_amount = serializers.DecimalField(max_digits=12, decimal_places=3, read_only=True)
    unit_price_at_entry = serializers.DecimalField(max_digits=10, decimal_places=2, read_only=True)
    total_cost = serializers.DecimalField(max_digits=12, decimal_places=2, read_only=True)
    new_wallet_balance = serializers.DecimalField(max_digits=12, decimal_places=2, read_only=True)
    notification_id = serializers.IntegerField(read_only=True)

    def validate_subscriber_id(self, value):
        try:
            subscriber = User.objects.get(pk=value, role=User.Role.SUBSCRIBER)
        except User.DoesNotExist:
            raise serializers.ValidationError("الساكن المحدد غير موجود.")

        try:
            meter = subscriber.water_meter
        except WaterMeter.DoesNotExist:
            raise serializers.ValidationError("هذا الساكن لا يملك عداد مياه مرتبطاً.")

        self.context["target_meter"] = meter
        return value

    def create(self, validated_data):
        request = self.context.get("request")
        recorded_by = request.user if request and request.user.is_authenticated else None
        meter = self.context["target_meter"]

        try:
            result = record_consumption(
                meter=meter,
                entry_type=validated_data["entry_type"],
                current_reading=validated_data.get("current_reading"),
                estimated_amount=validated_data.get("estimated_amount"),
                custom_unit_price=validated_data.get("custom_unit_price"),
                notes=validated_data.get("notes", ""),
                recorded_by=recorded_by,
            )
        except ValueError as exc:
            raise serializers.ValidationError({"detail": str(exc)})

        record = result["record"]
        wallet = result["wallet"]
        notification = result["notification"]

        return {
            "record_id": record.id,
            "entry_type": record.entry_type,
            "consumption_amount": record.consumption_amount,
            "unit_price_at_entry": record.unit_price_at_entry,
            "total_cost": record.total_cost,
            "notes": record.notes,
            "new_wallet_balance": wallet.balance,
            "notification_id": notification.id,
        }