from decimal import Decimal
import pytest
from django.urls import reverse
from rest_framework.test import APIClient

from accounts.models import SubscriberProfile, User
from audit.models import AuditLog
from meters.models import ConsumptionRecord, PricingConfig, WaterMeter
from notifications.models import NotificationLog
from tanks.models import TankInventory


@pytest.mark.django_db
class TestTanksNotificationsAuditAPI:
    def setup_method(self):
        self.client = APIClient()

        self.admin = User.objects.create_user(
            phone_number="+970599000001",
            full_name="مدير العمارة",
            role=User.Role.ADMIN,
            password="StrongPassword123!",
        )
        self.co_admin = User.objects.create_user(
            phone_number="+970599000002",
            full_name="مساعد المدير",
            role=User.Role.CO_ADMIN,
            password="StrongPassword123!",
        )
        self.subscriber = User.objects.create_user(
            phone_number="+970599000003",
            full_name="أحمد المشترك",
            role=User.Role.SUBSCRIBER,
            password="StrongPassword123!",
        )
        SubscriberProfile.objects.create(user=self.subscriber, apartment_number="A-101")
        self.meter = WaterMeter.objects.create(
            subscriber=self.subscriber,
            meter_number="M-101",
            last_reading=Decimal("10.00"),
        )
        PricingConfig.objects.create(default_cup_price=Decimal("2.50"))

    def _auth(self, user):
        login_url = reverse("token_obtain_pair")
        res = self.client.post(
            login_url,
            {"phone_number": user.phone_number, "password": "StrongPassword123!"},
            format="json",
        )
        assert res.status_code == 200
        token = res.data["access"]
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {token}")

    def test_tank_inventory_get_and_patch_permissions(self):
        url = reverse("tank-inventory")

        # المشترك ممنوع
        self._auth(self.subscriber)
        assert self.client.get(url).status_code == 403
        assert self.client.patch(url, {"current_volume": "50.00"}, format="json").status_code == 403

        # المساعد يمكنه القراءة والتحديث
        self._auth(self.co_admin)
        get_res = self.client.get(url)
        assert get_res.status_code == 200

        patch_res = self.client.patch(
            url,
            {
                "current_volume": "120.50",
                "name": "خزان السطح الرئيسي",
                "notes": "تعبئة صباحية",
            },
            format="json",
        )
        assert patch_res.status_code == 200
        assert Decimal(str(patch_res.data["current_volume"])) == Decimal("120.50")
        assert patch_res.data["updated_by_name"] == self.co_admin.full_name

        tank = TankInventory.objects.first()
        assert tank is not None
        assert tank.current_volume == Decimal("120.50")

        assert AuditLog.objects.filter(
            action=AuditLog.ActionType.UPDATE_TANK,
            target_model="TankInventory",
        ).exists()

    def test_notifications_list_links_and_mark_sent(self):
        # إنشاء إشعار يدوياً لاختبار العرض والروابط وتأكيد الإرسال
        notif = NotificationLog.objects.create(
            recipient=self.subscriber,
            message_body="فاتورة مياه تجريبية: 25.00",
        )

        list_url = reverse("notification-list")
        mark_url = reverse("notification-mark-sent", kwargs={"pk": notif.pk})

        # المشترك ممنوع
        self._auth(self.subscriber)
        assert self.client.get(list_url).status_code == 403
        assert self.client.patch(mark_url).status_code == 403

        # المشرف يعرض الإشعار ويتحقق من روابط SMS و WhatsApp
        self._auth(self.admin)
        res = self.client.get(list_url)
        assert res.status_code == 200
        items = res.data["results"] if isinstance(res.data, dict) and "results" in res.data else res.data
        assert len(items) == 1
        assert items[0]["sms_url"].startswith("sms:")
        assert items[0]["whatsapp_url"].startswith("https://wa.me/")
        assert items[0]["is_notified"] is False

        # تأكيد الإرسال
        mark_res = self.client.patch(mark_url)
        assert mark_res.status_code == 200
        assert mark_res.data["is_notified"] is True
        assert mark_res.data["notified_at"] is not None

        notif.refresh_from_db()
        assert notif.is_notified is True
        assert AuditLog.objects.filter(
            action=AuditLog.ActionType.MARK_NOTIFIED,
            target_id=str(notif.pk),
        ).exists()

    def test_audit_logs_admin_only_and_filtering(self):
        AuditLog.objects.create(
            actor=self.admin,
            action=AuditLog.ActionType.UPDATE_PRICING,
            target_model="PricingConfig",
            target_id="1",
            description="تحديث سعر الكوب",
        )
        AuditLog.objects.create(
            actor=self.co_admin,
            action=AuditLog.ActionType.UPDATE_TANK,
            target_model="TankInventory",
            target_id="1",
            description="تحديث المخزون",
        )

        url = reverse("audit-log-list")

        # المشترك والمساعد ممنوعان
        for user in (self.subscriber, self.co_admin):
            self._auth(user)
            assert self.client.get(url).status_code == 403

        # المشرف فقط مسموح له مع الفلترة
        self._auth(self.admin)
        res = self.client.get(url, {"action": AuditLog.ActionType.UPDATE_PRICING})
        assert res.status_code == 200
        items = res.data["results"] if isinstance(res.data, dict) and "results" in res.data else res.data
        assert len(items) == 1
        assert items[0]["action"] == AuditLog.ActionType.UPDATE_PRICING
        assert items[0]["actor_name"] == self.admin.full_name