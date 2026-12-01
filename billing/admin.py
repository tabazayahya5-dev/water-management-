from django.contrib import admin
from .models import Payment, SubscriberWallet, TreasuryTransaction


@admin.register(SubscriberWallet)
class SubscriberWalletAdmin(admin.ModelAdmin):
    list_display = ("id", "subscriber", "balance", "updated_at")
    search_fields = ("subscriber__full_name", "subscriber__phone_number")


@admin.register(TreasuryTransaction)
class TreasuryTransactionAdmin(admin.ModelAdmin):
    list_display = ("id", "transaction_type", "category", "amount", "description", "recorded_by", "created_at")
    list_filter = ("transaction_type", "category", "created_at")
    search_fields = ("description", "notes")


@admin.register(Payment)
class PaymentAdmin(admin.ModelAdmin):
    list_display = ("id", "wallet", "amount", "treasury_transaction", "recorded_by", "paid_at")
    list_filter = ("paid_at",)
    search_fields = ("wallet__subscriber__full_name", "wallet__subscriber__phone_number")