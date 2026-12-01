from django.contrib import admin
from .models import NotificationLog


@admin.register(NotificationLog)
class NotificationLogAdmin(admin.ModelAdmin):
    list_display = ("id", "recipient", "consumption_record", "is_notified", "notified_at", "created_at")
    list_filter = ("is_notified", "created_at")
    search_fields = ("recipient__full_name", "recipient__phone_number", "message_body")