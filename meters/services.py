from decimal import Decimal
from django.db import transaction
from accounts.models import User
from audit.models import AuditLog
from billing.models import SubscriberWallet
from notifications.models import NotificationLog
from notifications.services import build_consumption_message
from .models import ConsumptionRecord, PricingConfig, WaterMeter


def _resolve_unit_price(custom_unit_price: Decimal | None) -> Decimal:
    if custom_unit_price is not None:
        price = Decimal(str(custom_unit_price))
        if price < Decimal("0.00"):
            raise ValueError("سعر الكوب لا يمكن أن يكون سالباً.")
        return price.quantize(Decimal("0.01"))

    config = PricingConfig.objects.order_by("-id").first()
    if not config:
        raise ValueError("لم يتم ضبط سعر كوب افتراضي في النظام، ولا يوجد سعر ممرر لحظة الإدخال.")
    return config.default_cup_price.quantize(Decimal("0.01"))


@transaction.atomic
def record_consumption(
    *,
    meter: WaterMeter,
    entry_type: str,
    current_reading: Decimal | None = None,
    estimated_amount: Decimal | None = None,
    custom_unit_price: Decimal | None = None,
    notes: str = "",
    recorded_by: User | None = None,
):
    locked_meter = WaterMeter.objects.select_for_update().select_related("subscriber").get(pk=meter.pk)
    if not locked_meter.is_active:
        raise ValueError("هذا العداد غير نشط حالياً.")

    locked_wallet = SubscriberWallet.objects.select_for_update().get(subscriber=locked_meter.subscriber)
    unit_price = _resolve_unit_price(custom_unit_price)

    previous_reading = None
    actual_current_reading = None
    consumption_amount = None

    if entry_type == ConsumptionRecord.EntryType.METER_READING:
        if current_reading is None:
            raise ValueError("القراءة الحالية مطلوبة عند اختيار قراءة عداد فعلية.")

        previous_reading = locked_meter.last_reading
        actual_current_reading = Decimal(str(current_reading))

        if actual_current_reading < previous_reading:
            raise ValueError(
                f"القراءة الحالية ({actual_current_reading}) لا يمكن أن تكون أقل من القراءة السابقة ({previous_reading})."
            )

        consumption_amount = (actual_current_reading - previous_reading).quantize(Decimal("0.001"))
        locked_meter.last_reading = actual_current_reading
        locked_meter.save(update_fields=["last_reading"])

    elif entry_type == ConsumptionRecord.EntryType.ESTIMATED:
        if estimated_amount is None:
            raise ValueError("كمية الاستهلاك التقديري مطلوبة عند اختيار استهلاك تقديري مباشر.")

        consumption_amount = Decimal(str(estimated_amount)).quantize(Decimal("0.001"))
        if consumption_amount < Decimal("0.000"):
            raise ValueError("كمية الاستهلاك التقديري لا يمكن أن تكون سالبة.")
        # لا يتم تعديل locked_meter.last_reading في الاستهلاك التقديري المباشر
    else:
        raise ValueError("نوع تسجيل الاستهلاك غير مدعوم.")

    total_cost = (consumption_amount * unit_price).quantize(Decimal("0.01"))

    record = ConsumptionRecord.objects.create(
        meter=locked_meter,
        entry_type=entry_type,
        previous_reading=previous_reading,
        current_reading=actual_current_reading,
        consumption_amount=consumption_amount,
        unit_price_at_entry=unit_price,
        total_cost=total_cost,
        recorded_by=recorded_by,
        notes=notes.strip(),
    )

    # خصم التكلفة من محفظة الساكن فقط (يُسمح بالرصيد السالب) دون المساس بصندوق العمارة
    locked_wallet.balance = (locked_wallet.balance - total_cost).quantize(Decimal("0.01"))
    locked_wallet.save(update_fields=["balance", "updated_at"])

    message_body = build_consumption_message(
        subscriber=locked_meter.subscriber,
        meter_number=locked_meter.meter_number,
        entry_type_label=record.get_entry_type_display(),
        previous_reading=previous_reading,
        current_reading=actual_current_reading,
        consumption_amount=consumption_amount,
        unit_price=unit_price,
        total_cost=total_cost,
        new_balance=locked_wallet.balance,
    )

    notification = NotificationLog.objects.create(
        recipient=locked_meter.subscriber,
        consumption_record=record,
        message_body=message_body,
        is_notified=False,
    )

    AuditLog.objects.create(
        actor=recorded_by,
        action=AuditLog.ActionType.RECORD_CONSUMPTION,
        target_model="ConsumptionRecord",
        target_id=str(record.id),
        description=(
            f"تم تسجيل {record.get_entry_type_display()} للساكن {locked_meter.subscriber.full_name} "
            f"بكمية {consumption_amount} كوب وسعر {unit_price} وتكلفة {total_cost}؛ "
            f"الرصيد الجديد للمحفظة: {locked_wallet.balance}."
        ),
    )

    return {
        "record": record,
        "meter": locked_meter,
        "wallet": locked_wallet,
        "notification": notification,
    }