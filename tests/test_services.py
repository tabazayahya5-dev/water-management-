from decimal import Decimal
import pytest
from accounts.models import SubscriberProfile, User
from accounts.services import create_subscriber
from billing.models import SubscriberWallet, TreasuryTransaction
from meters.models import ConsumptionRecord, PricingConfig, WaterMeter
from meters.services import record_consumption
from billing.services import record_payment


@pytest.mark.django_db
def test_create_subscriber_creates_profile_wallet_and_meter():
    result = create_subscriber(
        phone_number="0599000111",
        full_name="أحمد محمود",
        apartment_number="101",
        meter_number="M-101",
        floor_number="الأول",
    )

    user = result["user"]
    assert isinstance(user, User)
    assert user.phone_number == "0599000111"
    assert user.role == User.Role.SUBSCRIBER
    assert user.must_change_password is True
    assert len(result["temporary_password"]) > 0

    assert SubscriberProfile.objects.filter(user=user, apartment_number="101").exists()
    assert SubscriberWallet.objects.filter(subscriber=user, balance=Decimal("0.00")).exists()
    assert WaterMeter.objects.filter(subscriber=user, meter_number="M-101", last_reading=Decimal("0.000")).exists()


@pytest.mark.django_db
def test_meter_reading_deducts_wallet_only_and_keeps_treasury_untouched():
    PricingConfig.objects.create(default_cup_price=Decimal("10.00"))
    sub = create_subscriber(
        phone_number="0599000222",
        full_name="سالم علي",
        apartment_number="102",
        meter_number="M-102",
    )
    meter = sub["meter"]
    wallet = sub["wallet"]

    outcome = record_consumption(
        meter=meter,
        entry_type=ConsumptionRecord.EntryType.METER_READING,
        current_reading=Decimal("15.500"),
        notes="قراءة شهرية",
    )

    meter.refresh_from_db()
    wallet.refresh_from_db()

    assert outcome["record"].consumption_amount == Decimal("15.500")
    assert outcome["record"].unit_price_at_entry == Decimal("10.00")
    assert outcome["record"].total_cost == Decimal("155.00")
    assert meter.last_reading == Decimal("15.500")
    assert wallet.balance == Decimal("-155.00")
    assert TreasuryTransaction.objects.count() == 0
    assert outcome["notification"].is_notified is False
    assert "155.00" in outcome["notification"].message_body


@pytest.mark.django_db
def test_estimated_consumption_does_not_change_last_reading():
    pricing = PricingConfig.objects.create(default_cup_price=Decimal("10.00"))
    sub = create_subscriber(
        phone_number="0599000333",
        full_name="خالد حسن",
        apartment_number="103",
        meter_number="M-103",
    )
    meter = sub["meter"]
    wallet = sub["wallet"]

    # أولاً: قراءة عداد فعلية ترفع last_reading إلى 20.000
    record_consumption(
        meter=meter,
        entry_type=ConsumptionRecord.EntryType.METER_READING,
        current_reading=Decimal("20.000"),
    )

    # ثانياً: استهلاك تقديري 0.500 كوب بسعر مخصص 12.00
    outcome = record_consumption(
        meter=meter,
        entry_type=ConsumptionRecord.EntryType.ESTIMATED,
        estimated_amount=Decimal("0.500"),
        custom_unit_price=Decimal("12.00"),
        notes="تسوية جزئية",
    )

    meter.refresh_from_db()
    wallet.refresh_from_db()
    pricing.refresh_from_db()

    assert outcome["record"].consumption_amount == Decimal("0.500")
    assert outcome["record"].unit_price_at_entry == Decimal("12.00")
    assert outcome["record"].total_cost == Decimal("6.00")
    assert meter.last_reading == Decimal("20.000")
    assert wallet.balance == Decimal("-206.00")
    assert pricing.default_cup_price == Decimal("10.00")


@pytest.mark.django_db
def test_record_payment_updates_wallet_and_treasury_cash_in_atomically():
    sub = create_subscriber(
        phone_number="0599000444",
        full_name="مروان سعيد",
        apartment_number="104",
        meter_number="M-104",
    )
    wallet = sub["wallet"]
    # نجعل رصيد المحفظة سالباً (-100.00) كأنه استهلاك بالآجل
    wallet.balance = Decimal("-100.00")
    wallet.save(update_fields=["balance", "updated_at"])

    result = record_payment(
        wallet=wallet,
        amount=Decimal("150.00"),
        notes="دفعة نقدية من الساكن",
    )

    wallet.refresh_from_db()
    payment = result["payment"]
    treasury_tx = result["treasury_transaction"]

    assert wallet.balance == Decimal("50.00")
    assert payment.amount == Decimal("150.00")
    assert payment.treasury_transaction == treasury_tx
    assert treasury_tx.transaction_type == TreasuryTransaction.TransactionType.CASH_IN
    assert treasury_tx.amount == Decimal("150.00")
    assert TreasuryTransaction.objects.filter(transaction_type=TreasuryTransaction.TransactionType.CASH_IN).count() == 1