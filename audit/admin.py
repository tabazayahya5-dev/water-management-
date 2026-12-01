from django.contrib import admin
from .models import AuditLog


@admin.register(AuditLog)
class AuditLogAdmin(admin.ModelAdmin):
    list_display = ("id", "action", "actor", "target_model", "target_id", "created_at")
    list_filter = ("action", "created_at")
    search_fields = ("target_model", "target_id", "description", "actor__full_name")