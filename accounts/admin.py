from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from .models import SubscriberProfile, User


@admin.register(User)
class UserAdmin(BaseUserAdmin):
    list_display = ("id", "phone_number", "full_name", "role", "must_change_password", "is_active", "is_staff")
    list_filter = ("role", "must_change_password", "is_active", "is_staff")
    search_fields = ("phone_number", "full_name")
    ordering = ("id",)

    fieldsets = (
        ("بيانات الدخول", {"fields": ("phone_number", "password")}),
        ("البيانات الشخصية والصلاحيات", {"fields": ("full_name", "role", "must_change_password", "is_active", "is_staff", "is_superuser")}),
        ("التواريخ", {"fields": ("created_at",)}),
    )
    add_fieldsets = (
        (
            "إنشاء حساب جديد",
            {
                "classes": ("wide",),
                "fields": ("phone_number", "full_name", "role", "must_change_password", "password1", "password2", "is_active", "is_staff"),
            },
        ),
    )
    readonly_fields = ("created_at",)


@admin.register(SubscriberProfile)
class SubscriberProfileAdmin(admin.ModelAdmin):
    list_display = ("id", "user", "apartment_number", "floor_number")
    search_fields = ("user__full_name", "user__phone_number", "apartment_number")