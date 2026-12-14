from django.urls import path
from .views import (
    ConsumptionListCreateView,
    PricingConfigView,
    SubscriberLastReadingView,
)

urlpatterns = [
    path("pricing/", PricingConfigView.as_view(), name="meters_pricing"),
    path(
        "subscribers/<int:subscriber_id>/last-reading/",
        SubscriberLastReadingView.as_view(),
        name="subscriber_last_reading",
    ),
    path("consumptions/", ConsumptionListCreateView.as_view(), name="consumptions_list_create"),
]