from django.urls import path
from rest_framework_simplejwt.views import TokenRefreshView
from .views import (
    ChangePasswordView,
    MeView,
    PhoneTokenObtainPairView,
    SubscriberDetailView,
    SubscriberListCreateView,
    LogoutView,
)

urlpatterns = [
    # Auth & Current User
    path("auth/login/", PhoneTokenObtainPairView.as_view(), name="token_obtain_pair"),
    path("auth/refresh/", TokenRefreshView.as_view(), name="token_refresh"),
    path("auth/change-password/", ChangePasswordView.as_view(), name="change_password"),
    path("accounts/me/", MeView.as_view(), name="me"),
    path("logout/", LogoutView.as_view(), name="logout"),
    # Subscribers Management
    path("accounts/subscribers/", SubscriberListCreateView.as_view(), name="subscribers_list_create"),
    path("accounts/subscribers/<int:pk>/", SubscriberDetailView.as_view(), name="subscriber_detail"),
]