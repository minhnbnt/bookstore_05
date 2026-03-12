from django.utils import timezone

from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status

from .models import Shipment, ShipmentLog
from .serializers import ShipmentSerializer, ShipmentLogSerializer

ORDER_SERVICE_URL = "http://order-service:8000"


class ShipmentCreate(APIView):
    """POST: create shipment for an order."""

    def post(self, request):
        order_id = request.data.get('order_id')
        if not order_id:
            return Response({"error": "order_id required"}, status=status.HTTP_400_BAD_REQUEST)

        if Shipment.objects.filter(order_id=order_id).exists():
            shipment = Shipment.objects.get(order_id=order_id)
            return Response(ShipmentSerializer(shipment).data, status=status.HTTP_200_OK)

        shipment = Shipment.objects.create(
            order_id=order_id,
            recipient_name=request.data.get('recipient_name', ''),
            recipient_phone=request.data.get('recipient_phone', ''),
            address=request.data.get('address', ''),
            estimated_date=request.data.get('estimated_date'),
            staff_id=request.data.get('staff_id'),
        )

        ShipmentLog.objects.create(
            shipment=shipment,
            status='pending',
            note='Shipment created',
        )

        return Response(ShipmentSerializer(shipment).data, status=status.HTTP_201_CREATED)


class ShipmentDetail(APIView):
    """GET a specific shipment."""

    def get(self, request, pk):
        try:
            shipment = Shipment.objects.prefetch_related('logs').get(pk=pk)
        except Shipment.DoesNotExist:
            return Response({"error": "Shipment not found"}, status=status.HTTP_404_NOT_FOUND)
        return Response(ShipmentSerializer(shipment).data)


class ShipmentByOrder(APIView):
    """GET shipment by order_id."""

    def get(self, request, order_id):
        try:
            shipment = Shipment.objects.prefetch_related('logs').get(order_id=order_id)
        except Shipment.DoesNotExist:
            return Response({"error": "Shipment not found"}, status=status.HTTP_404_NOT_FOUND)
        return Response(ShipmentSerializer(shipment).data)


class ShipmentStatusUpdate(APIView):
    """PATCH: update shipment status."""

    def patch(self, request, pk):
        try:
            shipment = Shipment.objects.get(pk=pk)
        except Shipment.DoesNotExist:
            return Response({"error": "Shipment not found"}, status=status.HTTP_404_NOT_FOUND)

        new_status = request.data.get('status')
        valid = [s[0] for s in Shipment.STATUS_CHOICES]
        if new_status not in valid:
            return Response(
                {"error": f"Invalid status. Must be one of: {valid}"},
                status=status.HTTP_400_BAD_REQUEST,
            )

        shipment.status = new_status
        if new_status == 'delivered':
            shipment.delivered_at = timezone.now()
        shipment.save()

        ShipmentLog.objects.create(
            shipment=shipment,
            status=new_status,
            location=request.data.get('location', ''),
            note=request.data.get('note', ''),
        )

        return Response(ShipmentSerializer(shipment).data)


class ShipmentTrack(APIView):
    """GET tracking logs for a shipment (public)."""

    def get(self, request, pk):
        try:
            shipment = Shipment.objects.get(pk=pk)
        except Shipment.DoesNotExist:
            return Response({"error": "Shipment not found"}, status=status.HTTP_404_NOT_FOUND)
        logs = ShipmentLog.objects.filter(shipment=shipment).order_by('-created_at')
        return Response({
            "tracking_code": shipment.tracking_code,
            "status": shipment.status,
            "logs": ShipmentLogSerializer(logs, many=True).data,
        })


class ShipmentAssign(APIView):
    """PATCH: assign a shipper (staff_id) to shipment."""

    def patch(self, request, pk):
        try:
            shipment = Shipment.objects.get(pk=pk)
        except Shipment.DoesNotExist:
            return Response({"error": "Shipment not found"}, status=status.HTTP_404_NOT_FOUND)

        staff_id = request.data.get('staff_id')
        if not staff_id:
            return Response({"error": "staff_id required"}, status=status.HTTP_400_BAD_REQUEST)

        shipment.staff_id = staff_id
        shipment.save()

        ShipmentLog.objects.create(
            shipment=shipment,
            status=shipment.status,
            note=f'Assigned to staff #{staff_id}',
        )

        return Response(ShipmentSerializer(shipment).data)