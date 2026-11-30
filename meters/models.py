from decimal import Decimal
from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models
from django.utils import timezone


class PricingConfig(models.Model):
    default_cup_price = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        verbose_name="سعر الكوب الافتراضي",
    )
    updated_at = models.DateTimeField(
        auto_now=True,
        verbose_name="آخر تحديث للسعر",
    )
    updated_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="pricing_updates",
        verbose_name="حدّثه",
    )

    class Meta:
        verbose_name = "إعدادات تسعير المياه"
        verbose_name_plural = "إعدادات تسعير المياه"

    def __str__(self):
        return f"سعر الكوب الافتراضي: {self.default_cup_price}"


class WaterMeter(models.Model):
    subscriber = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="water_meter",
        verbose_name="المشترك / الساكن",
    )
    meter_number = models.CharField(
        max_length=50,
        unique=True,
        verbose_name="رقم العداد",
    )
    last_reading = models.DecimalField(
        max_digits=10,
        decimal_places=3,
        default=Decimal("0.000"),
        verbose_name="آخر قراءة عداد فعلية",
    )
    is_active = models.BooleanField(
        default=True,
        verbose_name="العداد نشط",
    )
    notes = models.TextField(
        blank=True,
        verbose_name="ملاحظات العداد",
    )
    created_at = models.DateTimeField(
        default=timezone.now,
        verbose_name="تاريخ الإضافة",
    )

    class Meta:
        verbose_name = "عداد مياه"
        verbose_name_plural = "عدادات المياه"

    def __str__(self):
        return f"عداد {self.meter_number} - {self.subscriber.full_name}"


class ConsumptionRecord(models.Model):
    class EntryType(models.TextChoices):
        METER_READING = "METER_READING", "قراءة عداد فعلية"
        ESTIMATED = "ESTIMATED", "استهلاك تقديري مباشر"

    meter = models.ForeignKey(
        WaterMeter,
        on_delete=models.CASCADE,
        related_name="consumption_records",
        verbose_name="العداد",
    )
    entry_type = models.CharField(
        max_length=20,
        choices=EntryType.choices,
        default=EntryType.METER_READING,
        verbose_name="نوع تسجيل الاستهلاك",
    )
    previous_reading = models.DecimalField(
        max_digits=10,
        decimal_places=3,
        null=True,
        blank=True,
        verbose_name="القراءة السابقة",
    )
    current_reading = models.DecimalField(
        max_digits=10,
        decimal_places=3,
        null=True,
        blank=True,
        verbose_name="القراءة الحالية",
    )
    consumption_amount = models.DecimalField(
        max_digits=10,
        decimal_places=3,
        verbose_name="كمية الاستهلاك (كوب)",
    )
    unit_price_at_entry = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        verbose_name="سعر الكوب لحظة التسجيل",
    )
    total_cost = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        verbose_name="التكلفة الإجمالية",
    )
    recorded_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="recorded_consumptions",
        verbose_name="سجّله",
    )
    notes = models.TextField(
        blank=True,
        verbose_name="ملاحظات",
    )
    created_at = models.DateTimeField(
        default=timezone.now,
        verbose_name="تاريخ التسجيل",
    )

    class Meta:
        verbose_name = "سجل استهلاك"
        verbose_name_plural = "سجلات الاستهلاك"
        ordering = ["-created_at"]

    def clean(self):
        if self.entry_type == self.EntryType.METER_READING:
            if self.previous_reading is None or self.current_reading is None:
                raise ValidationError("يجب إدخال القراءة السابقة والحالية في حالة قراءة العداد الفعلية.")
            if self.current_reading < self.previous_reading:
                raise ValidationError("القراءة الحالية لا يمكن أن تكون أقل من القراءة السابقة.")
            computed_consumption = self.current_reading - self.previous_reading
            self.consumption_amount = computed_consumption
        elif self.entry_type == self.EntryType.ESTIMATED:
            if self.consumption_amount is None or self.consumption_amount < Decimal("0.000"):
                raise ValidationError("يجب إدخال كمية استهلاك تقديري صحيحة غير سالبة.")

        if self.unit_price_at_entry is not None and self.consumption_amount is not None:
            self.total_cost = (self.consumption_amount * self.unit_price_at_entry).quantize(Decimal("0.01"))

    def __str__(self):
        return f"{self.meter.subscriber.full_name} - {self.consumption_amount} كوب ({self.total_cost})"