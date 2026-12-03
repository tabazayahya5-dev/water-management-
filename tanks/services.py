from decimal import Decimal
from django.db import transaction
from accounts.models import User
from audit.models import AuditLog
from .models import TankInventory


@transaction.atomic
def update_tank_inventory(
    *,
    new_volume: Decimal,
    name: str = "مخزون مياه العمارة",
    notes: str = "",
    updated_by: User | None = None,
):
    volume = Decimal(str(new_volume)).quantize(Decimal("0.01"))
    if volume < Decimal("0.00"):
        raise ValueError("قيمة المخزون لا يمكن أن تكون سالبة.")

    tank = TankInventory.objects.select_for_update().first()
    if tank is None:
        tank = TankInventory.objects.create(
            name=name.strip() or "مخزون مياه العمارة",
            current_volume=volume,
            notes=notes.strip(),
            updated_by=updated_by,
        )
    else:
        tank.current_volume = volume
        if name.strip():
            tank.name = name.strip()
        if notes:
            tank.notes = notes.strip()
        tank.updated_by = updated_by
        tank.save(update_fields=["name", "current_volume", "notes", "updated_by", "updated_at"])

    AuditLog.objects.create(
        actor=updated_by,
        action=AuditLog.ActionType.UPDATE_TANK,
        target_model="TankInventory",
        target_id=str(tank.id),
        description=f"تم تحديث مخزون المياه ({tank.name}) إلى {tank.current_volume} كوب.",
    )

    return tank