from decimal import Decimal
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase
from accounts.models import User
from accounts.services import create_subscriber
from meters.models import ConsumptionRecord


class MetersAPITests(APITestCase):
    def setUp(self):
        self.admin = User.objects.create_user(
            phone_number="0599100001",
            password="AdminPassword123!",
            full_name="المشرف",
            role=User.Role.ADMIN,
        )
        self.co_admin = User.objects.create_user(
            phone_number="0599100002",
            password="CoAdminPassword123!",
            full_name="المساعد",
            role=User.Role.CO_ADMIN,
        )

        sub_data = create_subscriber(
            phone_number="0599100003",
            full_name="محمود الساكن",
            apartment_number="C-301",
            meter_number="M-301",
            floor_number="3",
            temporary_password="SubPassword123!",
            actor=self.admin,
        )
        self.subscriber = sub_data["user"]
        self.wallet = sub_data["wallet"]

    def _login_and_set_token(self, phone_number, password):
        res = self.client.post(
            reverse("token_obtain_pair"),
            {"phone_number": phone_number, "password": password},
            format="json",
        )
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {res.data['access']}")

    def test_pricing_last_reading_and_consumption_flow(self):
        # 1. المشرف يحدد سعر الكوب بـ 2.50
        self._login_and_set_token("0599100001", "AdminPassword123!")
        pricing_url = reverse("meters_pricing")
        patch_res = self.client.patch(
            pricing_url,
            {"default_cup_price": "2.50"},
            format="json",
        )
        self.assertEqual(patch_res.status_code, status.HTTP_200_OK)

        # 2. المساعد يفحص آخر قراءة وسعر الكوب للساكن
        self._login_and_set_token("0599100002", "CoAdminPassword123!")
        last_reading_url = reverse("subscriber_last_reading", kwargs={"subscriber_id": self.subscriber.id})
        last_res = self.client.get(last_reading_url)
        self.assertEqual(last_res.status_code, status.HTTP_200_OK)
        self.assertEqual(Decimal(str(last_res.data["last_reading"])), Decimal("0.000"))
        self.assertEqual(Decimal(str(last_res.data["default_cup_price"])), Decimal("2.50"))

        # 3. المساعد يسجل استهلاكاً فعلياً من 0.000 إلى 10.000 (التكلفة = 25.00)
        consumptions_url = reverse("consumptions_list_create")
        post_res = self.client.post(
            consumptions_url,
            {
                "subscriber_id": self.subscriber.id,
                "entry_type": ConsumptionRecord.EntryType.METER_READING,
                "current_reading": "10.000",
                "notes": "قراءة شهرية",
            },
            format="json",
        )
        self.assertEqual(post_res.status_code, status.HTTP_201_CREATED)
        self.assertEqual(Decimal(str(post_res.data["total_cost"])), Decimal("25.00"))
        self.assertEqual(Decimal(str(post_res.data["new_wallet_balance"])), Decimal("-25.00"))

        # 4. الساكن يدخل ويرى سجله فقط ولا يقدر يسجل استهلاكاً
        self._login_and_set_token("0599100003", "SubPassword123!")
        get_res = self.client.get(consumptions_url)
        self.assertEqual(get_res.status_code, status.HTTP_200_OK)
        self.assertEqual(len(get_res.data), 1)

        forbidden_res = self.client.post(
            consumptions_url,
            {
                "subscriber_id": self.subscriber.id,
                "entry_type": ConsumptionRecord.EntryType.ESTIMATED,
                "estimated_amount": "5.000",
            },
            format="json",
        )
        self.assertEqual(forbidden_res.status_code, status.HTTP_403_FORBIDDEN)