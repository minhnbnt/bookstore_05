from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from .models import Cart, CartItem
from .serializers import CartSerializer, CartItemSerializer
import requests

BOOK_SERVICE_URL = "http://book-service:8000"
CLOTHES_SERVICE_URL = "http://clothes-service:8000"


class CartCreate(APIView):
    """POST /carts/ — get or create a cart for a customer."""

    def post(self, request):
        customer_id = request.data.get("customer_id")
        if not customer_id:
            return Response(
                {"error": "customer_id is required"},
                status=status.HTTP_400_BAD_REQUEST,
            )
        cart, _ = Cart.objects.get_or_create(customer_id=customer_id)
        serializer = CartSerializer(cart)
        return Response(serializer.data, status=status.HTTP_200_OK)


class AddCartItem(APIView):
    """POST /carts/items/ — add a book or clothing item to a customer's cart.

    Accepts:
      { customer_id, product_type: 'book', book_id, quantity }
      { customer_id, product_type: 'clothing', variant_id, quantity }
    """

    def _verify_book(self, book_id):
        try:
            r = requests.get(f"{BOOK_SERVICE_URL}/books/{book_id}/", timeout=5)
        except Exception:
            return None, "Could not reach book-service"
        if r.status_code == 404:
            return None, "Book not found"
        if r.status_code != 200:
            return None, "Failed to verify book"
        return r.json(), None

    def _verify_clothing(self, variant_id):
        try:
            r = requests.get(f"{CLOTHES_SERVICE_URL}/clothes/variants/{variant_id}/", timeout=5)
        except Exception:
            return None, "Could not reach clothes-service"
        if r.status_code == 404:
            return None, "Clothing variant not found"
        if r.status_code != 200:
            return None, "Failed to verify clothing"
        return r.json(), None

    def _resolve_cart(self, request):
        customer_id = request.data.get("customer_id")
        if customer_id:
            cart, _ = Cart.objects.get_or_create(customer_id=customer_id)
            return cart, None

        cart_id = request.data.get("cart")
        if not cart_id:
            return None, {"error": "customer_id or cart is required"}
        try:
            cart = Cart.objects.get(pk=cart_id)
            return cart, None
        except Cart.DoesNotExist:
            return None, {"error": "Cart not found"}

    def post(self, request):
        product_type = request.data.get("product_type", "book")

        if product_type == "book":
            book_id = request.data.get("book_id")
            if not book_id:
                return Response(
                    {"error": "book_id is required for product_type='book'"},
                    status=status.HTTP_400_BAD_REQUEST,
                )
            book_data, error = self._verify_book(book_id)
            if error:
                return Response(
                    {"error": error},
                    status=status.HTTP_404_NOT_FOUND if "not found" in error else status.HTTP_502_BAD_GATEWAY,
                )

            cart, error = self._resolve_cart(request)
            if error:
                return Response(error, status=status.HTTP_400_BAD_REQUEST)

            quantity = int(request.data.get("quantity", 1))
            if quantity < 1:
                quantity = 1

            try:
                existing = CartItem.objects.get(cart=cart, product_type="book", book_id=book_id)
                existing.quantity += quantity
                existing.save()
                return Response(CartItemSerializer(existing).data, status=status.HTTP_200_OK)
            except CartItem.DoesNotExist:
                pass

            item = CartItem.objects.create(
                cart=cart, product_type="book", book_id=book_id,
                quantity=quantity, unit_price=book_data.get("price"),
            )
            serializer = CartItemSerializer(item)
            return Response(serializer.data, status=status.HTTP_201_CREATED)

        elif product_type == "clothing":
            variant_id = request.data.get("variant_id")
            if not variant_id:
                return Response(
                    {"error": "variant_id is required for product_type='clothing'"},
                    status=status.HTTP_400_BAD_REQUEST,
                )
            variant_data, error = self._verify_clothing(variant_id)
            if error:
                return Response(
                    {"error": error},
                    status=status.HTTP_404_NOT_FOUND if "not found" in error else status.HTTP_502_BAD_GATEWAY,
                )

            cart, error = self._resolve_cart(request)
            if error:
                return Response(error, status=status.HTTP_400_BAD_REQUEST)

            quantity = int(request.data.get("quantity", 1))
            if quantity < 1:
                quantity = 1

            try:
                existing = CartItem.objects.get(cart=cart, product_type="clothing", variant_id=variant_id)
                existing.quantity += quantity
                existing.save()
                return Response(CartItemSerializer(existing).data, status=status.HTTP_200_OK)
            except CartItem.DoesNotExist:
                pass

            item = CartItem.objects.create(
                cart=cart, product_type="clothing", variant_id=variant_id,
                quantity=quantity,
            )
            serializer = CartItemSerializer(item)
            return Response(serializer.data, status=status.HTTP_201_CREATED)

        return Response(
            {"error": "product_type must be 'book' or 'clothing'"},
            status=status.HTTP_400_BAD_REQUEST,
        )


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
        cart = Cart.objects.filter(customer_id=customer_id).first()
        if cart is None:
            return Response([], status=status.HTTP_200_OK)

        duplicates = Cart.objects.filter(customer_id=customer_id).exclude(pk=cart.pk)
        for dup in duplicates:
            for dup_item in CartItem.objects.filter(cart=dup):
                try:
                    if dup_item.product_type == "book":
                        canonical_item = CartItem.objects.get(
                            cart=cart, product_type="book", book_id=dup_item.book_id
                        )
                    else:
                        canonical_item = CartItem.objects.get(
                            cart=cart, product_type="clothing", variant_id=dup_item.variant_id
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