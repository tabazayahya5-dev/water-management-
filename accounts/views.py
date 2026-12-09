from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.views import TokenObtainPairView
from .serializers import ChangePasswordSerializer, PhoneTokenObtainPairSerializer


class PhoneTokenObtainPairView(TokenObtainPairView):
    serializer_class = PhoneTokenObtainPairSerializer


class ChangePasswordView(APIView):
    permission_classes = [IsAuthenticated]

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