from django.shortcuts import get_object_or_404
from drf_spectacular.utils import OpenApiTypes, extend_schema
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.views import TokenObtainPairView
from .models import User
from .permissions import IsAdminCoAdminOrSelf, IsAdminOrCoAdmin, IsAdminRole
from .serializers import (
    ChangePasswordSerializer,
    PhoneTokenObtainPairSerializer,
    SubscriberCreateSerializer,
    SubscriberListSerializer,
)


class PhoneTokenObtainPairView(TokenObtainPairView):
    serializer_class = PhoneTokenObtainPairSerializer


class ChangePasswordView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(request=ChangePasswordSerializer, responses={200: OpenApiTypes.OBJECT})
    def post(self, request):
        serializer = ChangePasswordSerializer(data=request.data, context={"request": request})
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(
            {"detail": "تم تغيير كلمة المرور بنجاح."},
            status=status.HTTP_200_OK,
        )


class MeView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(responses={200: OpenApiTypes.OBJECT})
    def get(self, request):
        user = request.user
        profile_data = None
        if hasattr(user, "subscriber_profile"):
            profile = user.subscriber_profile
            profile_data = {
                "apartment_number": profile.apartment_number,
                "floor_number": profile.floor_number,
                "notes": profile.notes,
            }

        return Response(
            {
                "id": user.id,
                "phone_number": user.phone_number,
                "full_name": user.full_name,
                "role": user.role,
                "must_change_password": user.must_change_password,
                "subscriber_profile": profile_data,
            },
            status=status.HTTP_200_OK,
        )


class SubscriberListCreateView(APIView):
    def get_permissions(self):
        if self.request.method == "POST":
            return [IsAdminRole()]
        return [IsAdminOrCoAdmin()]

    @extend_schema(responses={200: SubscriberListSerializer(many=True)})
    def get(self, request):
        subscribers = (
            User.objects.filter(role=User.Role.SUBSCRIBER)
            .select_related("subscriber_profile", "water_meter", "wallet")
            .order_by("id")
        )
        serializer = SubscriberListSerializer(subscribers, many=True)
        return Response(serializer.data, status=status.HTTP_200_OK)

    @extend_schema(request=SubscriberCreateSerializer, responses={201: SubscriberListSerializer})
    def post(self, request):
        serializer = SubscriberCreateSerializer(data=request.data, context={"request": request})
        serializer.is_valid(raise_exception=True)
        result_data = serializer.save()
        return Response(result_data, status=status.HTTP_201_CREATED)


class SubscriberDetailView(APIView):
    permission_classes = [IsAdminCoAdminOrSelf]

    @extend_schema(responses={200: SubscriberListSerializer})
    def get(self, request, pk):
        subscriber = get_object_or_404(
            User.objects.select_related("subscriber_profile", "water_meter", "wallet"),
            pk=pk,
            role=User.Role.SUBSCRIBER,
        )
        self.check_object_permissions(request, subscriber)
        serializer = SubscriberListSerializer(subscriber)
        return Response(serializer.data, status=status.HTTP_200_OK)