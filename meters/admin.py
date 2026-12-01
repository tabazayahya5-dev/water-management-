from django.contrib import admin
from .models import ConsumptionRecord, PricingConfig, WaterMeter


@admin.register(PricingConfig)
class PricingConfigAdmin(admin.ModelAdmin):
    list_display = ("id", "default_cup_price", "updated_by", "updated_at")


@admin.register(WaterMeter)
class WaterMeterAdmin(admin.ModelAdmin):
    list_display = ("id", "meter_number", "subscriber", "last_reading", "is_active", "created_at")
    list_filter = ("is_active",)
    search_fields = ("meter_number", "subscriber__full_name", "subscriber__phone_number")


@admin.register(ConsumptionRecord)
class ConsumptionRecordAdmin(admin.ModelAdmin):
    list_display = ("id", "meter", "entry_type", "consumption_amount", "unit_price_at_entry", "total_cost", "recorded_by", "created_at")
    list_filter = ("entry_type", "created_at")
    search_fields = ("meter__meter_number", "meter__subscriber__full_name")