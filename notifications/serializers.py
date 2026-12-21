from drf_spectacular.utils import OpenApiTypes, extend_schema_field
from rest_framework import serializers
from .models import NotificationLog


class NotificationLogSerializer(serializers.ModelSerializer):
    recipient_name = serializers.CharField(
        source="recipient.full_name", read_only=True
    )
    recipient_phone = serializers.CharField(
        source="recipient.phone_number", read_only=True
    )
    sms_url = serializers.SerializerMethodField()
    whatsapp_url = serializers.SerializerMethodField()

    class Meta:
        model = NotificationLog
        fields = [
            "id",
            "recipient",
            "recipient_name",
            "recipient_phone",
            "consumption_record",
            "message_body",
            "sms_url",
            "whatsapp_url",
            "is_notified",
            "notified_at",
            "created_at",
        ]
        read_only_fields = fields

    @extend_schema_field(OpenApiTypes.URI)
    def get_sms_url(self, obj):
        return obj.get_sms_url()

    @extend_schema_field(OpenApiTypes.URI)
    def get_whatsapp_url(self, obj):
        return obj.get_whatsapp_url()