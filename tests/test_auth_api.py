from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase
from accounts.models import User


class AuthFlowAPITests(APITestCase):
    def setUp(self):
        self.temp_password = "TempPassword123!"
        self.user = User.objects.create_user(
            phone_number="0599111222",
            password=self.temp_password,
            full_name="يحيى الساكن",
            role=User.Role.SUBSCRIBER,
            must_change_password=True,
        )
        self.login_url = reverse("token_obtain_pair")
        self.me_url = reverse("me")
        self.change_password_url = reverse("change_password")

    def test_login_me_and_change_password_flow(self):
        # 1. تسجيل الدخول بكلمة المرور المؤقتة
        login_res = self.client.post(
            self.login_url,
            {"phone_number": "0599111222", "password": self.temp_password},
            format="json",
        )
        self.assertEqual(login_res.status_code, status.HTTP_200_OK)
        self.assertIn("access", login_res.data)
        self.assertTrue(login_res.data["user"]["must_change_password"])

        access_token = login_res.data["access"]

        # 2. استعلام بيانات المستخدم الحالي بالتوكن
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {access_token}")
        me_res = self.client.get(self.me_url)
        self.assertEqual(me_res.status_code, status.HTTP_200_OK)
        self.assertEqual(me_res.data["phone_number"], "0599111222")

        # 3. تغيير كلمة المرور وإلغاء must_change_password
        new_password = "NewStrongPassword123!"
        change_res = self.client.post(
            self.change_password_url,
            {"old_password": self.temp_password, "new_password": new_password},
            format="json",
        )
        self.assertEqual(change_res.status_code, status.HTTP_200_OK)

        self.user.refresh_from_db()
        self.assertFalse(self.user.must_change_password)

        # 4. تجربة الدخول بكلمة المرور الجديدة
        relogin_res = self.client.post(
            self.login_url,
            {"phone_number": "0599111222", "password": new_password},
            format="json",
        )
        self.assertEqual(relogin_res.status_code, status.HTTP_200_OK)
        self.assertFalse(relogin_res.data["user"]["must_change_password"])