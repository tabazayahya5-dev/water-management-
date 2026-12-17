from django.urls import path
from .views import NotificationListView, NotificationMarkSentView

urlpatterns = [
    path("", NotificationListView.as_view(), name="notification-list"),
    path(
        "<int:pk>/mark-sent/",
        NotificationMarkSentView.as_view(),
        name="notification-mark-sent",
    ),
]