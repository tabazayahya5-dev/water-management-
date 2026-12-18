from decimal import Decimal
from django.db.models import Sum
from drf_spectacular.utils import OpenApiTypes, extend_schema
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from accounts.permissions import IsAdminOrCoAdmin, IsAdminRole
from .models import Payment, TreasuryTransaction
from .serializers import (
    PaymentCreateSerializer,
    PaymentListSerializer,
    ExpenseCreateSerializer,
    TreasuryTransactionSerializer,
)


class PaymentListCreateView(APIView):
    def get_permissions(self):
        if self.request.method == "POST":
            return [IsAdminOrCoAdmin()]
        return [IsAuthenticated()]

    @extend_schema(responses={200: PaymentListSerializer(many=True)})
    def get(self, request):
        queryset = (
            Payment.objects.select_related("wallet", "wallet__subscriber", "recorded_by").order_by("-id")
        )
        if request.user.role == "SUBSCRIBER":
            queryset = queryset.filter(wallet__subscriber=request.user)

        serializer = PaymentListSerializer(queryset, many=True)
        return Response(serializer.data, status=status.HTTP_200_OK)

    @extend_schema(request=PaymentCreateSerializer, responses={201: PaymentListSerializer})
    def post(self, request):
        serializer = PaymentCreateSerializer(data=request.data, context={"request": request})
        serializer.is_valid(raise_exception=True)
        result_data = serializer.save()
        return Response(result_data, status=status.HTTP_201_CREATED)


class ExpenseCreateView(APIView):
    permission_classes = [IsAdminOrCoAdmin]

    @extend_schema(request=ExpenseCreateSerializer, responses={201: TreasuryTransactionSerializer})
    def post(self, request):
        serializer = ExpenseCreateSerializer(data=request.data, context={"request": request})
        serializer.is_valid(raise_exception=True)
        result_data = serializer.save()
        return Response(result_data, status=status.HTTP_201_CREATED)


class TreasurySummaryView(APIView):
    permission_classes = [IsAdminOrCoAdmin]

    @extend_schema(responses={200: OpenApiTypes.OBJECT})
    def get(self, request):
        transactions = (
            TreasuryTransaction.objects.select_related("recorded_by").order_by("-id")
        )

        cash_in_total = (
            transactions.filter(transaction_type=TreasuryTransaction.TransactionType.CASH_IN)
            .aggregate(total=Sum("amount"))["total"] or Decimal("0.00")
        )
        cash_out_total = (
            transactions.filter(transaction_type=TreasuryTransaction.TransactionType.CASH_OUT)
            .aggregate(total=Sum("amount"))["total"] or Decimal("0.00")
        )
        net_balance = (cash_in_total - cash_out_total).quantize(Decimal("0.01"))

        serialized_txs = TreasuryTransactionSerializer(transactions, many=True).data

        return Response(
            {
                "cash_in_total": cash_in_total.quantize(Decimal("0.01")),
                "cash_out_total": cash_out_total.quantize(Decimal("0.01")),
                "net_balance": net_balance,
                "transactions": serialized_txs,
            },
            status=status.HTTP_200_OK,
        )