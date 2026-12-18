from django.shortcuts import get_object_or_404
from django_filters.rest_framework import DjangoFilterBackend
from drf_spectacular.utils import extend_schema
from rest_framework import generics, status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.permissions import IsAdminOrCoAdmin
from .models import NotificationLog
from .serializers import NotificationLogSerializer
from .services import mark_notification_as_sent


class NotificationListView(generics.ListAPIView):
    permission_classes = [IsAuthenticated, IsAdminOrCoAdmin]
    serializer_class = NotificationLogSerializer
    filter_backends = [DjangoFilterBackend]
    filterset_fields = ["is_notified", "recipient"]

    def get_queryset(self):
        return NotificationLog.objects.select_related(
            "recipient", "consumption_record"
        ).order_by("-created_at")


class NotificationMarkSentView(APIView):
    permission_classes = [IsAuthenticated, IsAdminOrCoAdmin]

    @extend_schema(
        request=None,
        responses={200: NotificationLogSerializer},
        description="تأكيد إرسال الإشعار وتحديث حالته إلى مرسل وتسجيل العملية في سجل التدقيق.",
    )
    def patch(self, request, pk):
        notification = get_object_or_404(
            NotificationLog.objects.select_related("recipient"), pk=pk
        )
        updated = mark_notification_as_sent(
            notification=notification, actor=request.user
        )
        serializer = NotificationLogSerializer(updated)
        return Response(serializer.data, status=status.HTTP_200_OK)