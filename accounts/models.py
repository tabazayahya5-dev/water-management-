from django.contrib.auth.models import AbstractBaseUser, BaseUserManager, PermissionsMixin
from django.db import models
from django.utils import timezone


class UserManager(BaseUserManager):
    def create_user(self, phone_number, password=None, **extra_fields):
        if not phone_number:
            raise ValueError("رقم الجوال مطلوب لإنشاء الحساب.")
        phone_number = str(phone_number).strip()
        extra_fields.setdefault("is_active", True)
        user = self.model(phone_number=phone_number, **extra_fields)
        if password:
            user.set_password(password)
        else:
            user.set_unusable_password()
        user.save(using=self._db)
        return user

    def create_superuser(self, phone_number, password=None, **extra_fields):
        extra_fields.setdefault("role", User.Role.ADMIN)
        extra_fields.setdefault("is_staff", True)
        extra_fields.setdefault("is_superuser", True)
        extra_fields.setdefault("is_active", True)
        extra_fields.setdefault("must_change_password", False)

        if extra_fields.get("is_staff") is not True:
            raise ValueError("المشرف العام يجب أن يملك is_staff=True.")
        if extra_fields.get("is_superuser") is not True:
            raise ValueError("المشرف العام يجب أن يملك is_superuser=True.")

        return self.create_user(phone_number=phone_number, password=password, **extra_fields)


class User(AbstractBaseUser, PermissionsMixin):
    class Role(models.TextChoices):
        ADMIN = "ADMIN", "مشرف رئيسي"
        CO_ADMIN = "CO_ADMIN", "مساعد / شريك"
        SUBSCRIBER = "SUBSCRIBER", "مشترك / ساكن"

    phone_number = models.CharField(
        max_length=20,
        unique=True,
        verbose_name="رقم الجوال",
    )
    full_name = models.CharField(
        max_length=150,
        verbose_name="الاسم الكامل",
    )
    role = models.CharField(
        max_length=20,
        choices=Role.choices,
        default=Role.SUBSCRIBER,
        verbose_name="الدور",
    )
    must_change_password = models.BooleanField(
        default=True,
        verbose_name="إلزام تغيير كلمة المرور عند أول دخول",
    )
    is_active = models.BooleanField(
        default=True,
        verbose_name="نشط",
    )
    is_staff = models.BooleanField(
        default=False,
        verbose_name="صلاحية لوحة الإدارة",
    )
    created_at = models.DateTimeField(
        default=timezone.now,
        verbose_name="تاريخ الإنشاء",
    )

    objects = UserManager()

    USERNAME_FIELD = "phone_number"
    REQUIRED_FIELDS = ["full_name"]

    class Meta:
        verbose_name = "مستخدم"
        verbose_name_plural = "المستخدمون"

    def __str__(self):
        return f"{self.full_name} ({self.phone_number})"


class SubscriberProfile(models.Model):
    user = models.OneToOneField(
        User,
        on_delete=models.CASCADE,
        related_name="subscriber_profile",
        verbose_name="حساب الساكن",
    )
    apartment_number = models.CharField(
        max_length=50,
        verbose_name="رقم الشقة / الوحدة",
    )
    floor_number = models.CharField(
        max_length=30,
        blank=True,
        verbose_name="الطابق",
    )
    notes = models.TextField(
        blank=True,
        verbose_name="ملاحظات",
    )

    class Meta:
        verbose_name = "ملف ساكن"
        verbose_name_plural = "ملفات السكان"

    def __str__(self):
        return f"{self.user.full_name} - شقة {self.apartment_number}" 