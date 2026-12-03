from decimal import Decimal
from django.db import transaction
from django.utils.crypto import get_random_string
from audit.models import AuditLog
from billing.models import SubscriberWallet
from meters.models import WaterMeter
from .models import SubscriberProfile, User


@transaction.atomic
def create_subscriber(
    *,
    phone_number: str,
    full_name: str,
    apartment_number: str,
    meter_number: str,
    floor_number: str = "",
    notes: str = "",
    temporary_password: str | None = None,
    actor: User | None = None,
):
    clean_phone = str(phone_number).strip()
    if not clean_phone:
        raise ValueError("رقم الجوال مطلوب لإضافة ساكن.")

    if User.objects.filter(phone_number=clean_phone).exists():
        raise ValueError("يوجد مستخدم مسجل مسبقاً برقم الجوال هذا.")

    password_to_set = temporary_password or get_random_string(length=10)

    user = User.objects.create_user(
        phone_number=clean_phone,
        password=password_to_set,
        full_name=full_name.strip(),
        role=User.Role.SUBSCRIBER,
        must_change_password=True,
        is_active=True,
        is_staff=False,
    )

    profile = SubscriberProfile.objects.create(
        user=user,
        apartment_number=apartment_number.strip(),
        floor_number=floor_number.strip(),
        notes=notes.strip(),
    )

    wallet = SubscriberWallet.objects.create(
        subscriber=user,
        balance=Decimal("0.00"),
    )

    meter = WaterMeter.objects.create(
        subscriber=user,
        meter_number=meter_number.strip(),
        last_reading=Decimal("0.000"),
        is_active=True,
    )

    AuditLog.objects.create(
        actor=actor,
        action=AuditLog.ActionType.CREATE_SUBSCRIBER,
        target_model="User",
        target_id=str(user.id),
        description=f"تم إنشاء حساب ساكن جديد ({user.full_name} - {user.phone_number}) للشقة {profile.apartment_number} بعداد {meter.meter_number}.",
    )

    return {
        "user": user,
        "profile": profile,
        "wallet": wallet,
        "meter": meter,
        "temporary_password": password_to_set,
    }