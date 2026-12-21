from drf_spectacular.utils import OpenApiTypes, extend_schema_field
from rest_framework import serializers
from .models import AuditLog


class AuditLogSerializer(serializers.ModelSerializer):
    actor_name = serializers.SerializerMethodField()
    action_display = serializers.CharField(
        source="get_action_display", read_only=True
    )

    class Meta:
        model = AuditLog
        fields = [
            "id",
            "actor",
            "actor_name",
            "action",
            "action_display",
            "target_model",
            "target_id",
            "description",
            "created_at",
        ]
        read_only_fields = fields
        
    @extend_schema_field(OpenApiTypes.STR)
    def get_actor_name(self, obj):
        return obj.actor.full_name if obj.actor else "النظام"