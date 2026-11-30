from urllib.parse import quote
from django.conf import settings
from django.db import models
from django.utils import timezone


class NotificationLog(models.Model):
    recipient = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="notifications",
        verbose_name="الساكن المستلم",
    )
    consumption_record = models.OneToOneField(
        "meters.ConsumptionRecord",
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="notification",
        verbose_name="حركة الاستهلاك المرتبطة",
    )
    message_body = models.TextField(
        verbose_name="نص الرسالة الجاهز",
    )
    is_notified = models.BooleanField(
        default=False,
        verbose_name="تم الإشعار",
    )
    notified_at = models.DateTimeField(
        null=True,
        blank=True,
        verbose_name="تاريخ الإرسال",
    )
    created_at = models.DateTimeField(
        default=timezone.now,
        verbose_name="تاريخ التوليد",
    )

    class Meta:
        verbose_name = "إشعار ساكن"
        verbose_name_plural = "إشعارات السكان"
        ordering = ["-created_at"]

    def get_sms_url(self):
        phone = self.recipient.phone_number.strip()
        return f"sms:{phone}?body={quote(self.message_body)}"

    def get_whatsapp_url(self):
        phone = "".join(ch for ch in self.recipient.phone_number if ch.isdigit())
        return f"https://wa.me/{phone}?text={quote(self.message_body)}"

    def __str__(self):
        status = "مُرسل" if self.is_notified else "بانتظار الإرسال"
        return f"إشعار {self.recipient.full_name} ({status})"