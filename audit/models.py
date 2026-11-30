from django.conf import settings
from django.db import models
from django.utils import timezone


class AuditLog(models.Model):
    class ActionType(models.TextChoices):
        CREATE_SUBSCRIBER = "CREATE_SUBSCRIBER", "إضافة ساكن"
        UPDATE_PRICING = "UPDATE_PRICING", "تعديل سعر الكوب"
        RECORD_CONSUMPTION = "RECORD_CONSUMPTION", "تسجيل استهلاك / قراءة"
        RECORD_PAYMENT = "RECORD_PAYMENT", "تسجيل دفعة ساكن"
        RECORD_EXPENSE = "RECORD_EXPENSE", "تسجيل مصروف صندوق"
        UPDATE_TANK = "UPDATE_TANK", "تحديث مخزون المياه"
        MARK_NOTIFIED = "MARK_NOTIFIED", "تأكيد إرسال إشعار"
        OTHER = "OTHER", "عملية أخرى"

    actor = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="audit_logs",
        verbose_name="المنفّذ",
    )
    action = models.CharField(
        max_length=30,
        choices=ActionType.choices,
        default=ActionType.OTHER,
        verbose_name="نوع العملية",
    )
    target_model = models.CharField(
        max_length=100,
        verbose_name="اسم السجل / النموذج",
    )
    target_id = models.CharField(
        max_length=50,
        blank=True,
        verbose_name="معرّف السجل",
    )
    description = models.TextField(
        verbose_name="تفاصيل العملية",
    )
    created_at = models.DateTimeField(
        default=timezone.now,
        verbose_name="وقت التنفيذ",
    )

    class Meta:
        verbose_name = "سجل تدقيق"
        verbose_name_plural = "سجلات التدقيق"
        ordering = ["-created_at"]

    def __str__(self):
        actor_name = self.actor.full_name if self.actor else "النظام"
        return f"[{self.get_action_display()}] بواسطة {actor_name} - {self.created_at:%Y-%m-%d %H:%M}"