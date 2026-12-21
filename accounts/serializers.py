from django.contrib.auth import get_user_model
from drf_spectacular.utils import OpenApiTypes, extend_schema_field
from rest_framework import serializers
from rest_framework_simplejwt.serializers import TokenObtainPairSerializer
from meters.models import WaterMeter
from .services import create_subscriber

User = get_user_model()


class PhoneTokenObtainPairSerializer(TokenObtainPairSerializer):
    def validate(self, attrs):
        data = super().validate(attrs)
        data["user"] = {
            "id": self.user.id,
            "phone_number": self.user.phone_number,
            "full_name": self.user.full_name,
            "role": self.user.role,
            "must_change_password": self.user.must_change_password,
        }
        return data


class ChangePasswordSerializer(serializers.Serializer):
    old_password = serializers.CharField(write_only=True, required=True)
    new_password = serializers.CharField(write_only=True, required=True, min_length=8)

    def validate_old_password(self, value):
        user = self.context["request"].user
        if not user.check_password(value):
            raise serializers.ValidationError("كلمة المرور الحالية غير صحيحة.")
        return value

    def save(self, **kwargs):
        user = self.context["request"].user
        user.set_password(self.validated_data["new_password"])
        user.must_change_password = False
        user.save(update_fields=["password", "must_change_password"])
        return user


class SubscriberCreateSerializer(serializers.Serializer):
    phone_number = serializers.CharField(max_length=20)
    full_name = serializers.CharField(max_length=150)
    apartment_number = serializers.CharField(max_length=30)
    meter_number = serializers.CharField(max_length=50)
    floor_number = serializers.CharField(max_length=20, required=False, allow_blank=True, default="")
    notes = serializers.CharField(required=False, allow_blank=True, default="")
    user_id = serializers.IntegerField(read_only=True)
    temporary_password = serializers.CharField(read_only=True)

    def validate_phone_number(self, value):
        cleaned = value.strip()
        if not cleaned:
            raise serializers.ValidationError("رقم الجوال مطلوب لإضافة ساكن.")
        if User.objects.filter(phone_number=cleaned).exists():
            raise serializers.ValidationError("يوجد مستخدم مسجل مسبقاً برقم الجوال هذا.")
        return cleaned

    def validate_meter_number(self, value):
        cleaned = value.strip()
        if not cleaned:
            raise serializers.ValidationError("رقم العداد مطلوب.")
        if WaterMeter.objects.filter(meter_number=cleaned).exists():
            raise serializers.ValidationError("رقم العداد هذا مسجل مسبقاً لساكن آخر.")
        return cleaned

    def create(self, validated_data):
        request = self.context.get("request")
        actor = request.user if request and request.user.is_authenticated else None

        try:
            result = create_subscriber(
                phone_number=validated_data["phone_number"],
                full_name=validated_data["full_name"],
                apartment_number=validated_data["apartment_number"],
                meter_number=validated_data["meter_number"],
                floor_number=validated_data.get("floor_number", ""),
                notes=validated_data.get("notes", ""),
                actor=actor,
            )
        except ValueError as exc:
            raise serializers.ValidationError({"detail": str(exc)})

        user = result["user"]
        profile = result["profile"]
        meter = result["meter"]

        return {
            "user_id": user.id,
            "phone_number": user.phone_number,
            "full_name": user.full_name,
            "apartment_number": profile.apartment_number,
            "floor_number": profile.floor_number,
            "meter_number": meter.meter_number,
            "notes": profile.notes,
            "temporary_password": result["temporary_password"],
        }


class SubscriberListSerializer(serializers.ModelSerializer):
    apartment_number = serializers.SerializerMethodField()
    floor_number = serializers.SerializerMethodField()
    meter_number = serializers.SerializerMethodField()
    last_reading = serializers.SerializerMethodField()
    wallet_balance = serializers.SerializerMethodField()

    class Meta:
        model = User
        fields = [
            "id",
            "phone_number",
            "full_name",
            "is_active",
            "must_change_password",
            "apartment_number",
            "floor_number",
            "meter_number",
            "last_reading",
            "wallet_balance",
        ]

    @extend_schema_field(OpenApiTypes.STR)
    def get_apartment_number(self, obj):
        profile = getattr(obj, "subscriber_profile", None)
        return profile.apartment_number if profile else None

    @extend_schema_field(OpenApiTypes.STR)
    def get_floor_number(self, obj):
        profile = getattr(obj, "subscriber_profile", None)
        return profile.floor_number if profile else None

    @extend_schema_field(OpenApiTypes.STR)
    def get_meter_number(self, obj):
        meter = getattr(obj, "water_meter", None)
        return meter.meter_number if meter else None

    @extend_schema_field(OpenApiTypes.DECIMAL)
    def get_last_reading(self, obj):
        meter = getattr(obj, "water_meter", None)
        return meter.last_reading if meter else None

    @extend_schema_field(OpenApiTypes.DECIMAL)
    def get_wallet_balance(self, obj):
        wallet = getattr(obj, "wallet", None)
        return wallet.balance if wallet else None