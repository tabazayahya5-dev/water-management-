from django.shortcuts import get_object_or_404
from drf_spectacular.utils import OpenApiTypes, extend_schema
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.permissions import IsAdminOrCoAdmin, IsAdminRole
from .models import ConsumptionRecord, PricingConfig, WaterMeter
from .serializers import (
    ConsumptionCreateSerializer,
    ConsumptionRecordSerializer,
    PricingConfigSerializer,
)


class PricingConfigView(APIView):
    def get_permissions(self):
        if self.request.method == "PATCH":
            return [IsAdminRole()]
        return [IsAdminOrCoAdmin()]

    def _get_or_create_config(self):
        config = PricingConfig.objects.order_by("-id").first()
        if not config:
            config = PricingConfig.objects.create(default_cup_price="0.00")
        return config

    @extend_schema(responses={200: PricingConfigSerializer})
    def get(self, request):
        config = self._get_or_create_config()
        serializer = PricingConfigSerializer(config)
        return Response(serializer.data, status=status.HTTP_200_OK)

    @extend_schema(request=PricingConfigSerializer, responses={200: PricingConfigSerializer})
    def patch(self, request):
        config = self._get_or_create_config()
        serializer = PricingConfigSerializer(config, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(serializer.data, status=status.HTTP_200_OK)


class SubscriberLastReadingView(APIView):
    permission_classes = [IsAdminOrCoAdmin]

    @extend_schema(responses={200: OpenApiTypes.OBJECT})
    def get(self, request, subscriber_id):
        meter = get_object_or_404(
            WaterMeter.objects.select_related("subscriber"),
            subscriber__id=subscriber_id,
            subscriber__role="SUBSCRIBER",
        )
        latest_pricing = PricingConfig.objects.order_by("-id").first()
        default_cup_price = latest_pricing.default_cup_price if latest_pricing else None

        return Response(
            {
                "subscriber_id": meter.subscriber.id,
                "subscriber_name": meter.subscriber.full_name,
                "meter_id": meter.id,
                "meter_number": meter.meter_number,
                "last_reading": meter.last_reading,
                "is_active": meter.is_active,
                "default_cup_price": default_cup_price,
            },
            status=status.HTTP_200_OK,
        )


class ConsumptionListCreateView(APIView):
    def get_permissions(self):
        if self.request.method == "POST":
            return [IsAdminOrCoAdmin()]
        return [IsAuthenticated()]

    @extend_schema(responses={200: ConsumptionRecordSerializer(many=True)})
    def get(self, request):
        queryset = (
            ConsumptionRecord.objects.select_related("meter", "meter__subscriber")
            .order_by("-id")
        )
        if request.user.role == "SUBSCRIBER":
            queryset = queryset.filter(meter__subscriber=request.user)

        serializer = ConsumptionRecordSerializer(queryset, many=True)
        return Response(serializer.data, status=status.HTTP_200_OK)

    @extend_schema(request=ConsumptionCreateSerializer, responses={201: ConsumptionRecordSerializer})
    def post(self, request):
        serializer = ConsumptionCreateSerializer(data=request.data, context={"request": request})
        serializer.is_valid(raise_exception=True)
        result_data = serializer.save()
        return Response(result_data, status=status.HTTP_201_CREATED)