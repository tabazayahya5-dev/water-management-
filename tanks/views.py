from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.permissions import IsAdminOrCoAdmin
from .models import TankInventory
from .serializers import TankInventorySerializer, TankInventoryUpdateSerializer


class TankInventoryView(APIView):
    permission_classes = [IsAuthenticated, IsAdminOrCoAdmin]

    def get(self, request):
        tank = TankInventory.objects.select_related("updated_by").first()
        if tank is None:
            return Response(
                {
                    "id": None,
                    "name": "مخزون مياه العمارة",
                    "current_volume": "0.00",
                    "notes": "",
                    "updated_by_name": None,
                    "updated_at": None,
                },
                status=status.HTTP_200_OK,
            )

        serializer = TankInventorySerializer(tank)
        return Response(serializer.data, status=status.HTTP_200_OK)

    def patch(self, request):
        serializer = TankInventoryUpdateSerializer(
            data=request.data,
            context={"request": request},
        )
        serializer.is_valid(raise_exception=True)
        tank = serializer.save()
        output = TankInventorySerializer(tank)
        return Response(output.data, status=status.HTTP_200_OK)