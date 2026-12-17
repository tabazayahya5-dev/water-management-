from django.urls import path
from .views import TankInventoryView

urlpatterns = [
    path("inventory/", TankInventoryView.as_view(), name="tank-inventory"),
]