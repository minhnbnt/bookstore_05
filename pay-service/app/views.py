from django.utils import timezone

from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status

from .models import Payment, Refund
from .serializers import PaymentSerializer, RefundSerializer

ORDER_SERVICE_URL = "http://order-service:8000"


class PaymentListCreate(APIView):
    """POST: create payment. GET: list all."""

    def get(self, request):
        payments = Payment.objects.all().order_by('-created_at')
        return Response(PaymentSerializer(payments, many=True).data)

    def post(self, request):
        serializer = PaymentSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
        serializer.save()
        return Response(serializer.data, status=status.HTTP_201_CREATED)


class PaymentDetail(APIView):
    """GET a specific payment."""

    def get(self, request, pk):
        try:
            payment = Payment.objects.get(pk=pk)
        except Payment.DoesNotExist:
            return Response({"error": "Payment not found"}, status=status.HTTP_404_NOT_FOUND)
        return Response(PaymentSerializer(payment).data)


class PaymentByOrder(APIView):
    """GET payment by order_id."""

    def get(self, request, order_id):
        try:
            payment = Payment.objects.get(order_id=order_id)
        except Payment.DoesNotExist:
            return Response({"error": "Payment not found"}, status=status.HTTP_404_NOT_FOUND)
        return Response(PaymentSerializer(payment).data)


class PaymentConfirm(APIView):
    """POST: confirm a payment (COD / staff confirms)."""

    def post(self, request, pk):
        try:
            payment = Payment.objects.get(pk=pk)
        except Payment.DoesNotExist:
            return Response({"error": "Payment not found"}, status=status.HTTP_404_NOT_FOUND)

        if payment.status != 'pending':
            return Response(
                {"error": f"Payment is already {payment.status}"},
                status=status.HTTP_400_BAD_REQUEST,
            )

        payment.status = 'paid'
        payment.paid_at = timezone.now()
        payment.transaction_id = request.data.get('transaction_id', f'COD-{payment.id}')
        payment.save()
        return Response(PaymentSerializer(payment).data)


class PaymentRefund(APIView):
    """POST: request a refund."""

    def post(self, request, pk):
        try:
            payment = Payment.objects.get(pk=pk)
        except Payment.DoesNotExist:
            return Response({"error": "Payment not found"}, status=status.HTTP_404_NOT_FOUND)

        if payment.status != 'paid':
            return Response(
                {"error": "Only paid payments can be refunded"},
                status=status.HTTP_400_BAD_REQUEST,
            )

        amount = request.data.get('amount', payment.amount)
        reason = request.data.get('reason', '')
        if not reason:
            return Response({"error": "Reason is required"}, status=status.HTTP_400_BAD_REQUEST)

        refund = Refund.objects.create(
            payment=payment,
            amount=amount,
            reason=reason,
        )

        payment.status = 'refunded'
        payment.save()

        return Response(RefundSerializer(refund).data, status=status.HTTP_201_CREATED)


class PaymentWebhook(APIView):
    """POST: receive payment gateway callback (placeholder)."""

    def post(self, request):
        # Placeholder for VNPay/MoMo webhook integration
        return Response({"message": "Webhook received"})