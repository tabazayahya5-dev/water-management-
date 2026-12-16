from django.urls import path
from .views import (
    ExpenseCreateView,
    PaymentListCreateView,
    TreasurySummaryView,
)

urlpatterns = [
    path("payments/", PaymentListCreateView.as_view(), name="billing_payments"),
    path("expenses/", ExpenseCreateView.as_view(), name="billing_expenses"),
    path("treasury/", TreasurySummaryView.as_view(), name="billing_treasury"),
]