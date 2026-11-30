from decimal import Decimal
from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models
from django.utils import timezone


class SubscriberWallet(models.Model):
    subscriber = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="wallet",
        verbose_name="المشترك / الساكن",
    )
    balance = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=Decimal("0.00"),
        verbose_name="الرصيد الحالي",
    )
    updated_at = models.DateTimeField(
        auto_now=True,
        verbose_name="آخر تحديث للرصيد",
    )

    class Meta:
        verbose_name = "محفظة مشترك"
        verbose_name_plural = "محافظ المشتركين"

    def __str__(self):
        return f"محفظة {self.subscriber.full_name} - الرصيد: {self.balance}"


class TreasuryTransaction(models.Model):
    class TransactionType(models.TextChoices):
        CASH_IN = "CASH_IN", "إيراد نقدي"
        CASH_OUT = "CASH_OUT", "مصروف نقدي"

    class ExpenseCategory(models.TextChoices):
        SUBSCRIBER_PAYMENT = "SUBSCRIBER_PAYMENT", "دفعة ساكن"
        MAINTENANCE = "MAINTENANCE", "صيانة"
        PIPES = "PIPES", "مواسير ووصلات"
        GENERATOR_ELECTRICITY = "GENERATOR_ELECTRICITY", "كهرباء مولدات"
        TANK_REFILL = "TANK_REFILL", "تعبئة خزانات"
        OTHER = "OTHER", "أخرى"

    transaction_type = models.CharField(
        max_length=10,
        choices=TransactionType.choices,
        verbose_name="نوع الحركة النقدية",
    )
    category = models.CharField(
        max_length=30,
        choices=ExpenseCategory.choices,
        default=ExpenseCategory.OTHER,
        verbose_name="التصنيف",
    )
    amount = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        verbose_name="المبلغ النقدي",
    )
    description = models.CharField(
        max_length=255,
        blank=True,
        verbose_name="البيان / الوصف",
    )
    notes = models.TextField(
        blank=True,
        verbose_name="ملاحظات",
    )
    recorded_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="treasury_transactions",
        verbose_name="سجّلها",
    )
    created_at = models.DateTimeField(
        default=timezone.now,
        verbose_name="تاريخ الحركة",
    )

    class Meta:
        verbose_name = "حركة صندوق العمارة"
        verbose_name_plural = "حركات صندوق العمارة"
        ordering = ["-created_at"]

    def clean(self):
        if self.amount is None or self.amount <= Decimal("0.00"):
            raise ValidationError("يجب أن يكون المبلغ النقدي أكبر من الصفر.")

    def __str__(self):
        return f"{self.get_transaction_type_display()} - {self.amount}"


class Payment(models.Model):
    wallet = models.ForeignKey(
        SubscriberWallet,
        on_delete=models.CASCADE,
        related_name="payments",
        verbose_name="محفظة المشترك",
    )
    treasury_transaction = models.OneToOneField(
        TreasuryTransaction,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="payment_record",
        verbose_name="حركة الصندوق المرتبطة",
    )
    amount = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        verbose_name="قيمة الدفعة",
    )
    notes = models.TextField(
        blank=True,
        verbose_name="ملاحظات الدفعة",
    )
    recorded_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="recorded_payments",
        verbose_name="استلمها / سجّلها",
    )
    paid_at = models.DateTimeField(
        default=timezone.now,
        verbose_name="تاريخ الدفع",
    )

    class Meta:
        verbose_name = "دفعة ساكن"
        verbose_name_plural = "دفعات السكان"
        ordering = ["-paid_at"]

    def clean(self):
        if self.amount is None or self.amount <= Decimal("0.00"):
            raise ValidationError("يجب أن تكون قيمة الدفعة أكبر من الصفر.")

    def __str__(self):
        return f"دفعة {self.amount} - {self.wallet.subscriber.full_name}"