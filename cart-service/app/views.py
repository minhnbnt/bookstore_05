from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from .models import Cart, CartItem
from .serializers import CartSerializer, CartItemSerializer
import requests

BOOK_SERVICE_URL = "http://book-service:8000"


class CartCreate(APIView):
    """POST /carts/ — get or create a cart for a customer."""

    def post(self, request):
        customer_id = request.data.get("customer_id")
        if not customer_id:
            return Response(
                {"error": "customer_id is required"},
                status=status.HTTP_400_BAD_REQUEST,
            )
        # Always get-or-create so we never accumulate duplicate carts
        cart, _ = Cart.objects.get_or_create(customer_id=customer_id)
        serializer = CartSerializer(cart)
        return Response(serializer.data, status=status.HTTP_200_OK)


class AddCartItem(APIView):
    """POST /carts/items/ — add a book to a customer's cart.

    Accepts either:
      { customer_id, book_id, quantity }   ← preferred (api-gateway sends this)
      { cart, book_id, quantity }           ← legacy (cart pk)
    """

    def post(self, request):
        book_id = request.data.get("book_id")
        if not book_id:
            return Response(
                {"error": "book_id is required"},
                status=status.HTTP_400_BAD_REQUEST,
            )

        # Verify book exists
        try:
            r = requests.get(f"{BOOK_SERVICE_URL}/books/{book_id}/", timeout=5)
        except Exception:
            return Response(
                {"error": "Could not reach book-service"},
                status=status.HTTP_502_BAD_GATEWAY,
            )
        if r.status_code == 404:
            return Response(
                {"error": "Book not found"},
                status=status.HTTP_404_NOT_FOUND,
            )
        if r.status_code != 200:
            return Response(
                {"error": "Failed to verify book"},
                status=status.HTTP_502_BAD_GATEWAY,
            )

        # Resolve cart — prefer customer_id, fall back to cart pk
        customer_id = request.data.get("customer_id")
        if customer_id:
            cart, _ = Cart.objects.get_or_create(customer_id=customer_id)
        else:
            cart_id = request.data.get("cart")
            if not cart_id:
                return Response(
                    {"error": "customer_id or cart is required"},
                    status=status.HTTP_400_BAD_REQUEST,
                )
            try:
                cart = Cart.objects.get(pk=cart_id)
            except Cart.DoesNotExist:
                return Response(
                    {"error": "Cart not found"},
                    status=status.HTTP_404_NOT_FOUND,
                )

        quantity = int(request.data.get("quantity", 1))
        if quantity < 1:
            quantity = 1

        # Merge if item already exists
        try:
            existing = CartItem.objects.get(cart=cart, book_id=book_id)
            existing.quantity += quantity
            existing.save()
            serializer = CartItemSerializer(existing)
            return Response(serializer.data, status=status.HTTP_200_OK)
        except CartItem.DoesNotExist:
            pass

        item = CartItem.objects.create(cart=cart, book_id=book_id, quantity=quantity)
        serializer = CartItemSerializer(item)
        return Response(serializer.data, status=status.HTTP_201_CREATED)


class CartItemDetail(APIView):
    """PATCH /carts/items/<id>/ — update quantity.
       DELETE /carts/items/<id>/ — remove item.
    """

    def _get_item(self, item_id):
        try:
            return CartItem.objects.get(pk=item_id)
        except CartItem.DoesNotExist:
            return None

    def patch(self, request, item_id):
        item = self._get_item(item_id)
        if item is None:
            return Response(
                {"error": "Item not found"}, status=status.HTTP_404_NOT_FOUND
            )

        quantity = request.data.get("quantity")
        if quantity is None:
            return Response(
                {"error": "quantity is required"},
                status=status.HTTP_400_BAD_REQUEST,
            )
        try:
            quantity = int(quantity)
        except (ValueError, TypeError):
            return Response(
                {"error": "quantity must be an integer"},
                status=status.HTTP_400_BAD_REQUEST,
            )

        if quantity <= 0:
            item.delete()
            return Response({"deleted": True}, status=status.HTTP_200_OK)

        item.quantity = quantity
        item.save()
        return Response(CartItemSerializer(item).data, status=status.HTTP_200_OK)

    def delete(self, request, item_id):
        item = self._get_item(item_id)
        if item is None:
            return Response(
                {"error": "Item not found"}, status=status.HTTP_404_NOT_FOUND
            )
        item.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)


class ViewCart(APIView):
    """GET /carts/<customer_id>/ — list all items in customer's cart."""

    def get(self, request, customer_id):
        # Use filter+first so MultipleObjectsReturned never happens
        cart = Cart.objects.filter(customer_id=customer_id).first()
        if cart is None:
            # No cart yet → return empty list (not 404) so callers don't crash
            return Response([], status=status.HTTP_200_OK)

        # Consolidate duplicate carts if any exist (data healing)
        duplicates = Cart.objects.filter(customer_id=customer_id).exclude(pk=cart.pk)
        for dup in duplicates:
            # Move items from duplicate carts into the canonical one
            for dup_item in CartItem.objects.filter(cart=dup):
                try:
                    canonical_item = CartItem.objects.get(
                        cart=cart, book_id=dup_item.book_id
                    )
                    canonical_item.quantity += dup_item.quantity
                    canonical_item.save()
                    dup_item.delete()
                except CartItem.DoesNotExist:
                    dup_item.cart = cart
                    dup_item.save()
            dup.delete()

        items = CartItem.objects.filter(cart=cart)
        return Response(CartItemSerializer(items, many=True).data, status=status.HTTP_200_OK)


class ClearCart(APIView):
    """DELETE /carts/<customer_id>/clear/ — remove all items (after checkout)."""

    def delete(self, request, customer_id):
        cart = Cart.objects.filter(customer_id=customer_id).first()
        if cart is None:
            return Response({"deleted": 0}, status=status.HTTP_200_OK)

        deleted_count, _ = CartItem.objects.filter(cart=cart).delete()
        return Response({"deleted": deleted_count}, status=status.HTTP_200_OK)