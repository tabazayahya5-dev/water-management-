from decimal import Decimal
from django.db import transaction
from accounts.models import User
from audit.models import AuditLog
from .models import Payment, SubscriberWallet, TreasuryTransaction


@transaction.atomic
def record_payment(
    *,
    wallet: SubscriberWallet,
    amount: Decimal,
    notes: str = "",
    recorded_by: User | None = None,
):
    payment_amount = Decimal(str(amount))
    if payment_amount <= Decimal("0.00"):
        raise ValueError("قيمة الدفعة يجب أن تكون أكبر من الصفر.")

    locked_wallet = SubscriberWallet.objects.select_for_update().get(pk=wallet.pk)
    locked_wallet.balance = (locked_wallet.balance + payment_amount).quantize(Decimal("0.01"))
    locked_wallet.save(update_fields=["balance", "updated_at"])

    treasury_tx = TreasuryTransaction.objects.create(
        transaction_type=TreasuryTransaction.TransactionType.CASH_IN,
        category=TreasuryTransaction.ExpenseCategory.SUBSCRIBER_PAYMENT,
        amount=payment_amount,
        description=f"دفعة نقدية من الساكن {locked_wallet.subscriber.full_name}",
        notes=notes.strip(),
        recorded_by=recorded_by,
    )

    payment = Payment.objects.create(
        wallet=locked_wallet,
        treasury_transaction=treasury_tx,
        amount=payment_amount,
        notes=notes.strip(),
        recorded_by=recorded_by,
    )

    AuditLog.objects.create(
        actor=recorded_by,
        action=AuditLog.ActionType.RECORD_PAYMENT,
        target_model="Payment",
        target_id=str(payment.id),
        description=(
            f"تم تسجيل دفعة بقيمة {payment_amount} للساكن {locked_wallet.subscriber.full_name} "
            f"(الرصيد الحالي للمحفظة: {locked_wallet.balance}) وتحديث صندوق العمارة (CASH_IN)."
        ),
    )

    return {
        "payment": payment,
        "wallet": locked_wallet,
        "treasury_transaction": treasury_tx,
    }

@transaction.atomic
def record_expense(
    *,
    amount: Decimal,
    category: str = TreasuryTransaction.ExpenseCategory.OTHER,
    description: str = "",
    notes: str = "",
    recorded_by: User | None = None,
):
    expense_amount = Decimal(str(amount))
    if expense_amount <= Decimal("0.00"):
        raise ValueError("قيمة المصروف يجب أن تكون أكبر من الصفر.")

    if category == TreasuryTransaction.ExpenseCategory.SUBSCRIBER_PAYMENT:
        raise ValueError("لا يمكن تسجيل مصروف تحت تصنيف دفعة ساكن.")

    treasury_tx = TreasuryTransaction.objects.create(
        transaction_type=TreasuryTransaction.TransactionType.CASH_OUT,
        category=category,
        amount=expense_amount,
        description=description.strip(),
        notes=notes.strip(),
        recorded_by=recorded_by,
    )

    AuditLog.objects.create(
        actor=recorded_by,
        action=AuditLog.ActionType.RECORD_EXPENSE,
        target_model="TreasuryTransaction",
        target_id=str(treasury_tx.id),
        description=(
            f"تم تسجيل مصروف نقدي (CASH_OUT) بقيمة {expense_amount} "
            f"بتصنيف ({treasury_tx.get_category_display()}) - {treasury_tx.description or 'بدون وصف'}."
        ),
    )

    return treasury_tx