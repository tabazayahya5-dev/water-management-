from decimal import Decimal
from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models


class TankInventory(models.Model):
    name = models.CharField(
        max_length=100,
        default="مخزون مياه العمارة",
        verbose_name="اسم المخزون / الخزان",
    )
    current_volume = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=Decimal("0.00"),
        verbose_name="المخزون الحالي (كوب)",
    )
    notes = models.TextField(
        blank=True,
        verbose_name="ملاحظات",
    )
    updated_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="tank_updates",
        verbose_name="آخر من عدّله",
    )
    updated_at = models.DateTimeField(
        auto_now=True,
        verbose_name="تاريخ آخر تحديث",
    )

    class Meta:
        verbose_name = "مخزون المياه"
        verbose_name_plural = "مخزون المياه"

    def clean(self):
        if self.current_volume is None or self.current_volume < Decimal("0.00"):
            raise ValidationError("قيمة المخزون لا يمكن أن تكون سالبة.")

    def __str__(self):
        return f"{self.name}: {self.current_volume} كوب"