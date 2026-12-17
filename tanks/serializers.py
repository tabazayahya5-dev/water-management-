from rest_framework import serializers
from .models import TankInventory
from .services import update_tank_inventory


class TankInventorySerializer(serializers.ModelSerializer):
    updated_by_name = serializers.CharField(
        source="updated_by.full_name", read_only=True, default=None
    )

    class Meta:
        model = TankInventory
        fields = [
            "id",
            "name",
            "current_volume",
            "notes",
            "updated_by_name",
            "updated_at",
        ]


class TankInventoryUpdateSerializer(serializers.Serializer):
    current_volume = serializers.DecimalField(max_digits=12, decimal_places=2)
    name = serializers.CharField(max_length=100, required=False, allow_blank=True, default="")
    notes = serializers.CharField(required=False, allow_blank=True, default="")

    def create(self, validated_data):
        request = self.context.get("request")
        updated_by = request.user if request and request.user.is_authenticated else None

        try:
            tank = update_tank_inventory(
                new_volume=validated_data["current_volume"],
                name=validated_data.get("name", ""),
                notes=validated_data.get("notes", ""),
                updated_by=updated_by,
            )
        except ValueError as exc:
            raise serializers.ValidationError({"detail": str(exc)})

        return tank