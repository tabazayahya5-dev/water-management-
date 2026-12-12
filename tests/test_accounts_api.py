from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase
from accounts.models import User


class AccountsSubscribersAPITests(APITestCase):
    def setUp(self):
        self.admin = User.objects.create_user(
            phone_number="0599000001",
            password="AdminPassword123!",
            full_name="المشرف الرئيسي",
            role=User.Role.ADMIN,
        )
        self.co_admin = User.objects.create_user(
            phone_number="0599000002",
            password="CoAdminPassword123!",
            full_name="المساعد",
            role=User.Role.CO_ADMIN,
        )
        self.list_create_url = reverse("subscribers_list_create")

    def _auth_as(self, user):
        login_res = self.client.post(
            reverse("token_obtain_pair"),
            {"phone_number": user.phone_number, "password": "AdminPassword123!" if user == self.admin else "CoAdminPassword123!"},
            format="json",
        )
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {login_res.data['access']}")

    def test_admin_can_create_and_list_subscribers(self):
        self._auth_as(self.admin)

        res = self.client.post(
            self.list_create_url,
            {
                "phone_number": "0599555666",
                "full_name": "أحمد الساكن",
                "apartment_number": "A-101",
                "meter_number": "M-101",
                "floor_number": "1",
                "notes": "شقة أمامية",
            },
            format="json",
        )
        self.assertEqual(res.status_code, status.HTTP_201_CREATED)
        self.assertIn("temporary_password", res.data)

        list_res = self.client.get(self.list_create_url)
        self.assertEqual(list_res.status_code, status.HTTP_200_OK)
        self.assertEqual(len(list_res.data), 1)

    def test_co_admin_cannot_create_subscriber(self):
        self._auth_as(self.co_admin)

        res = self.client.post(
            self.list_create_url,
            {
                "phone_number": "0599555777",
                "full_name": "محاولة إضافة",
                "apartment_number": "B-201",
                "meter_number": "M-201",
            },
            format="json",
        )
        self.assertEqual(res.status_code, status.HTTP_403_FORBIDDEN)