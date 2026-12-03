from decimal import Decimal
from django.utils import timezone
from accounts.models import User
from audit.models import AuditLog
from notifications.models import NotificationLog


def format_balance_status(balance: Decimal) -> str:
    if balance < Decimal("0.00"):
        return f"رصيد مستحق عليكم (دين): {abs(balance)}"
    if balance > Decimal("0.00"):
        return f"رصيد دائن لصالحكم (دفع مسبق): {balance}"
    return "الرصيد متزن (0.00)"


def build_consumption_message(
    *,
    subscriber: User,
    meter_number: str,
    entry_type_label: str,
    previous_reading: Decimal | None,
    current_reading: Decimal | None,
    consumption_amount: Decimal,
    unit_price: Decimal,
    total_cost: Decimal,
    new_balance: Decimal,
) -> str:
    lines = [
        f"مرحباً {subscriber.full_name}،",
        f"تم تسجيل حركة استهلاك مياه جديدة (العداد: {meter_number}) - النوع: {entry_type_label}.",
    ]

    if previous_reading is not None and current_reading is not None:
        lines.append(f"القراءة السابقة: {previous_reading} | القراءة الحالية: {current_reading}")

    lines.extend([
        f"كمية الاستهلاك: {consumption_amount} كوب",
        f"سعر الكوب المعتمد: {unit_price}",
        f"التكلفة المخصومة: {total_cost}",
        format_balance_status(new_balance),
    ])

    return "\n".join(lines)


def mark_notification_as_sent(*, notification: NotificationLog, actor: User | None = None) -> NotificationLog:
    if not notification.is_notified:
        notification.is_notified = True
        notification.notified_at = timezone.now()
        notification.save(update_fields=["is_notified", "notified_at"])

        AuditLog.objects.create(
            actor=actor,
            action=AuditLog.ActionType.MARK_NOTIFIED,
            target_model="NotificationLog",
            target_id=str(notification.id),
            description=f"تم تأكيد إرسال الإشعار رقم {notification.id} للساكن {notification.recipient.full_name}.",
        )
    return notification
