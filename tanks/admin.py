from django.contrib import admin
from .models import TankInventory


@admin.register(TankInventory)
class TankInventoryAdmin(admin.ModelAdmin):
    list_display = ("id", "name", "current_volume", "updated_by", "updated_at")
    search_fields = ("name", "notes")