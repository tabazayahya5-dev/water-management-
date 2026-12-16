from decimal import Decimal
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase
from accounts.models import User
from accounts.services import create_subscriber
from billing.models import TreasuryTransaction


class BillingAPITests(APITestCase):
    def setUp(self):
        self.admin = User.objects.create_user(
            phone_number="0599200001",
            password="AdminPassword123!",
            full_name="المشرف",
            role=User.Role.ADMIN,
        )
        self.co_admin = User.objects.create_user(
            phone_number="0599200002",
            password="CoAdminPassword123!",
            full_name="المساعد",
            role=User.Role.CO_ADMIN,
        )

        sub_data = create_subscriber(
            phone_number="0599200003",
            full_name="سامي الساكن",
            apartment_number="D-401",
            meter_number="M-401",
            floor_number="4",
            temporary_password="SubPassword123!",
            actor=self.admin,
        )
        self.subscriber = sub_data["user"]

    def _login_and_set_token(self, phone_number, password):
        res = self.client.post(
            reverse("token_obtain_pair"),
            {"phone_number": phone_number, "password": password},
            format="json",
        )
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {res.data['access']}")

    def test_payments_expenses_treasury_and_permissions(self):
        # 1. المساعد يسجل دفعة بقيمة 100.00 للساكن
        self._login_and_set_token("0599200002", "CoAdminPassword123!")
        payments_url = reverse("billing_payments")
        pay_res = self.client.post(
            payments_url,
            {
                "subscriber_id": self.subscriber.id,
                "amount": "100.00",
                "notes": "دفعة نقدية",
            },
            format="json",
        )
        self.assertEqual(pay_res.status_code, status.HTTP_201_CREATED)
        self.assertEqual(Decimal(str(pay_res.data["new_wallet_balance"])), Decimal("100.00"))

        # 2. المساعد يسجل مصروفاً بقيمة 30.00
        expenses_url = reverse("billing_expenses")
        exp_res = self.client.post(
            expenses_url,
            {
                "amount": "30.00",
                "category": TreasuryTransaction.ExpenseCategory.OTHER,
                "description": "صيانة بسيطة",
            },
            format="json",
        )
        self.assertEqual(exp_res.status_code, status.HTTP_201_CREATED)

        # 3. المساعد يتحقق من ملخص الصندوق (100 - 30 = 70)
        treasury_url = reverse("billing_treasury")
        tr_res = self.client.get(treasury_url)
        self.assertEqual(tr_res.status_code, status.HTTP_200_OK)
        self.assertEqual(Decimal(str(tr_res.data["cash_in_total"])), Decimal("100.00"))
        self.assertEqual(Decimal(str(tr_res.data["cash_out_total"])), Decimal("30.00"))
        self.assertEqual(Decimal(str(tr_res.data["net_balance"])), Decimal("70.00"))

        # 4. الساكن يرى دفعاته ولا يملك صلاحية الوصول للصندوق
        self._login_and_set_token("0599200003", "SubPassword123!")
        sub_payments_res = self.client.get(payments_url)
        self.assertEqual(sub_payments_res.status_code, status.HTTP_200_OK)
        self.assertEqual(len(sub_payments_res.data), 1)

        forbidden_treasury_res = self.client.get(treasury_url)
        self.assertEqual(forbidden_treasury_res.status_code, status.HTTP_403_FORBIDDEN)