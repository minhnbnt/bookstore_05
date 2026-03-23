import requests
from decimal import Decimal

from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status

from .models import Order, OrderItem, OrderStatusLog
from .serializers import (
    OrderSerializer, OrderCreateSerializer,
    OrderStatusLogSerializer,
)

BOOK_SERVICE_URL = "http://book-service:8000"
CLOTHES_SERVICE_URL = "http://clothes-service:8000"
CART_SERVICE_URL = "http://cart-service:8000"
PAY_SERVICE_URL = "http://pay-service:8000"
SHIP_SERVICE_URL = "http://ship-service:8000"


class OrderListCreate(APIView):
    """
    GET: list all orders (staff/manager).
    POST: create order from cart (checkout).
    """

    def get(self, request):
        orders = Order.objects.prefetch_related('items').all().order_by('-created_at')
        serializer = OrderSerializer(orders, many=True)
        return Response(serializer.data)

    def _fetch_book(self, book_id):
        try:
            r = requests.get(f"{BOOK_SERVICE_URL}/books/{book_id}/", timeout=5)
            if r.status_code == 200:
                return r.json(), None
            return None, f"Book {book_id} not found"
        except Exception as e:
            return None, f"Cannot reach book-service for book {book_id}: {e}"

    def _fetch_clothing_variant(self, variant_id):
        try:
            r = requests.get(f"{CLOTHES_SERVICE_URL}/clothes/variants/{variant_id}/", timeout=5)
            if r.status_code == 200:
                return r.json(), None
            return None, f"Clothing variant {variant_id} not found"
        except Exception as e:
            return None, f"Cannot reach clothes-service for variant {variant_id}: {e}"

    def post(self, request):
        serializer = OrderCreateSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        data = serializer.validated_data
        customer_id = data['customer_id']
        items_input = data['items']

        if not items_input:
            return Response({"error": "Cart is empty"}, status=status.HTTP_400_BAD_REQUEST)

        order_items = []
        total_amount = Decimal('0')
        errors = []

        for item in items_input:
            product_type = item.get('product_type', 'book')

            if product_type == 'book':
                book_id = item.get('book_id')
                quantity = item.get('quantity', 1)

                if not book_id:
                    errors.append("book_id is required for book items")
                    continue

                book, error = self._fetch_book(book_id)
                if error:
                    errors.append(error)
                    continue

                if book.get('stock', 0) < quantity:
                    errors.append(f"Insufficient stock for '{book.get('title', book_id)}' (need {quantity}, have {book.get('stock', 0)})")
                    continue

                unit_price = Decimal(str(book['price']))
                subtotal = unit_price * quantity
                total_amount += subtotal

                order_items.append({
                    'product_type': 'book',
                    'book_id': book_id,
                    'book_title': book.get('title', ''),
                    'book_author': book.get('author', ''),
                    'unit_price': unit_price,
                    'quantity': quantity,
                    'subtotal': subtotal,
                })

            elif product_type == 'clothing':
                variant_id = item.get('variant_id')
                quantity = item.get('quantity', 1)

                if not variant_id:
                    errors.append("variant_id is required for clothing items")
                    continue

                variant, error = self._fetch_clothing_variant(variant_id)
                if error:
                    errors.append(error)
                    continue

                if variant.get('stock', 0) < quantity:
                    errors.append(f"Insufficient stock for '{variant.get('clothing_name', variant_id)}' (need {quantity}, have {variant.get('stock', 0)})")
                    continue

                unit_price = Decimal(str(variant.get('clothing_price', variant.get('price', 0))))
                subtotal = unit_price * quantity
                total_amount += subtotal

                order_items.append({
                    'product_type': 'clothing',
                    'variant_id': variant_id,
                    'clothing_name': variant.get('clothing_name', ''),
                    'clothing_size': variant.get('size', ''),
                    'clothing_color': variant.get('color', ''),
                    'clothing_material': '',
                    'unit_price': unit_price,
                    'quantity': quantity,
                    'subtotal': subtotal,
                })

        if errors:
            return Response({"errors": errors}, status=status.HTTP_400_BAD_REQUEST)

        order = Order.objects.create(
            customer_id=customer_id,
            total_amount=total_amount,
            shipping_address=data.get('shipping_address', {}),
            note=data.get('note', ''),
        )

        for oi in order_items:
            OrderItem.objects.create(order=order, **oi)

        OrderStatusLog.objects.create(
            order=order,
            old_status='',
            new_status='pending',
            changed_by='system',
            note='Order created via checkout',
        )

        for oi in order_items:
            if oi['product_type'] == 'book':
                try:
                    requests.patch(
                        f"{BOOK_SERVICE_URL}/books/{oi['book_id']}/",
                        json={"reduce_stock": oi['quantity']},
                        timeout=5,
                    )
                except Exception:
                    pass
            elif oi['product_type'] == 'clothing':
                try:
                    requests.patch(
                        f"{CLOTHES_SERVICE_URL}/clothes/variants/{oi['variant_id']}/stock/reduce/",
                        json={"reduce_stock": oi['quantity'], "reference_id": order.id},
                        timeout=5,
                    )
                except Exception:
                    pass

        try:
            requests.delete(
                f"{CART_SERVICE_URL}/carts/{customer_id}/clear/",
                timeout=5,
            )
        except Exception:
            pass

        try:
            requests.post(
                f"{PAY_SERVICE_URL}/payments/",
                json={
                    "order_id": order.id,
                    "customer_id": customer_id,
                    "amount": str(total_amount),
                    "method": "cod",
                },
                timeout=5,
            )
        except Exception:
            pass

        return Response(OrderSerializer(order).data, status=status.HTTP_201_CREATED)


class OrderDetail(APIView):
    """GET a single order with items."""

    def get(self, request, pk):
        try:
            order = Order.objects.prefetch_related('items').get(pk=pk)
        except Order.DoesNotExist:
            return Response({"error": "Order not found"}, status=status.HTTP_404_NOT_FOUND)
        return Response(OrderSerializer(order).data)


class CustomerOrders(APIView):
    """GET orders for a specific customer."""

    def get(self, request, customer_id):
        orders = Order.objects.prefetch_related('items').filter(
            customer_id=customer_id
        ).order_by('-created_at')
        return Response(OrderSerializer(orders, many=True).data)


class OrderStatusUpdate(APIView):
    """PATCH to update order status."""

    def patch(self, request, pk):
        try:
            order = Order.objects.get(pk=pk)
        except Order.DoesNotExist:
            return Response({"error": "Order not found"}, status=status.HTTP_404_NOT_FOUND)

        new_status = request.data.get('status')
        valid_statuses = [s[0] for s in Order.STATUS_CHOICES]
        if new_status not in valid_statuses:
            return Response(
                {"error": f"Invalid status. Must be one of: {valid_statuses}"},
                status=status.HTTP_400_BAD_REQUEST,
            )

        old_status = order.status
        order.status = new_status
        order.save()

        OrderStatusLog.objects.create(
            order=order,
            old_status=old_status,
            new_status=new_status,
            changed_by=request.data.get('changed_by', 'system'),
            note=request.data.get('note', ''),
        )

        return Response(OrderSerializer(order).data)


class OrderCancel(APIView):
    """POST to cancel an order (only if pending)."""

    def post(self, request, pk):
        try:
            order = Order.objects.get(pk=pk)
        except Order.DoesNotExist:
            return Response({"error": "Order not found"}, status=status.HTTP_404_NOT_FOUND)

        if order.status != 'pending':
            return Response(
                {"error": "Only pending orders can be cancelled"},
                status=status.HTTP_400_BAD_REQUEST,
            )

        old_status = order.status
        order.status = 'cancelled'
        order.save()

        OrderStatusLog.objects.create(
            order=order,
            old_status=old_status,
            new_status='cancelled',
            changed_by=request.data.get('changed_by', 'customer'),
            note=request.data.get('note', 'Cancelled by customer'),
        )

        for item in order.items.all():
            if item.product_type == 'book':
                try:
                    requests.post(
                        f"{BOOK_SERVICE_URL}/books/{item.book_id}/stock/restock/",
                        json={"quantity": item.quantity, "reason": "order_cancelled"},
                        timeout=5,
                    )
                except Exception:
                    pass
            elif item.product_type == 'clothing':
                try:
                    requests.post(
                        f"{CLOTHES_SERVICE_URL}/clothes/variants/{item.variant_id}/stock/restock/",
                        json={"quantity": item.quantity, "reason": "order_cancelled"},
                        timeout=5,
                    )
                except Exception:
                    pass

        return Response(OrderSerializer(order).data)


class OrderLogs(APIView):
    """GET status change logs for an order."""

    def get(self, request, pk):
        try:
            order = Order.objects.get(pk=pk)
        except Order.DoesNotExist:
            return Response({"error": "Order not found"}, status=status.HTTP_404_NOT_FOUND)
        logs = OrderStatusLog.objects.filter(order=order).order_by('-created_at')
        return Response(OrderStatusLogSerializer(logs, many=True).data)