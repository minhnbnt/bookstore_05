import json
from unittest.mock import patch, MagicMock

from django.test import TestCase

from .models import Cart, CartItem


class CartServiceTests(TestCase):
    def test_create_cart(self):
        res = self.client.post(
            "/carts/",
            data=json.dumps({"customer_id": 101}),
            content_type="application/json",
        )
        self.assertEqual(res.status_code, 200)
        self.assertTrue(Cart.objects.filter(customer_id=101).exists())

    def test_create_cart_duplicate(self):
        Cart.objects.create(customer_id=101)
        res = self.client.post(
            "/carts/",
            data=json.dumps({"customer_id": 101}),
            content_type="application/json",
        )
        self.assertEqual(res.status_code, 200)
        self.assertEqual(Cart.objects.filter(customer_id=101).count(), 1)

    @patch("app.views.requests.get")
    def test_add_book_item(self, mock_get):
        mock_get.return_value = MagicMock(
            status_code=200,
            json=MagicMock(return_value={"id": 1, "price": "90000.00"})
        )

        res = self.client.post(
            "/carts/items/",
            data=json.dumps({"customer_id": 101, "product_type": "book", "book_id": 1, "quantity": 2}),
            content_type="application/json",
        )
        self.assertEqual(res.status_code, 201)
        self.assertEqual(CartItem.objects.count(), 1)
        item = CartItem.objects.first()
        self.assertEqual(item.book_id, 1)
        self.assertEqual(item.quantity, 2)

    @patch("app.views.requests.get")
    def test_add_clothing_item(self, mock_get):
        mock_get.return_value = MagicMock(
            status_code=200,
            json=MagicMock(return_value={
                "id": 1, "clothing_name": "T-Shirt",
                "clothing_price": "150000.00", "size": "M", "color": "blue"
            })
        )

        res = self.client.post(
            "/carts/items/",
            data=json.dumps({"customer_id": 101, "product_type": "clothing", "variant_id": 5, "quantity": 1}),
            content_type="application/json",
        )
        self.assertEqual(res.status_code, 201)
        self.assertEqual(CartItem.objects.count(), 1)

    @patch("app.views.requests.get")
    def test_add_existing_book_increases_quantity(self, mock_get):
        mock_get.return_value = MagicMock(
            status_code=200,
            json=MagicMock(return_value={"id": 1, "price": "90000.00"})
        )

        cart = Cart.objects.create(customer_id=101)
        CartItem.objects.create(
            cart=cart, product_type="book", book_id=1, quantity=2, unit_price="90000.00"
        )

        res = self.client.post(
            "/carts/items/",
            data=json.dumps({"customer_id": 101, "product_type": "book", "book_id": 1, "quantity": 3}),
            content_type="application/json",
        )
        self.assertEqual(res.status_code, 200)
        item = CartItem.objects.get(cart=cart, book_id=1)
        self.assertEqual(item.quantity, 5)

    def test_update_item_quantity(self):
        cart = Cart.objects.create(customer_id=101)
        item = CartItem.objects.create(cart=cart, product_type="book", book_id=1, quantity=2)

        res = self.client.patch(
            f"/carts/items/{item.id}/",
            data=json.dumps({"quantity": 5}),
            content_type="application/json",
        )
        self.assertEqual(res.status_code, 200)
        item.refresh_from_db()
        self.assertEqual(item.quantity, 5)

    def test_delete_item_with_zero_quantity(self):
        cart = Cart.objects.create(customer_id=101)
        item = CartItem.objects.create(cart=cart, product_type="book", book_id=1, quantity=2)

        res = self.client.patch(
            f"/carts/items/{item.id}/",
            data=json.dumps({"quantity": 0}),
            content_type="application/json",
        )
        self.assertEqual(res.status_code, 200)
        self.assertFalse(CartItem.objects.filter(pk=item.id).exists())

    def test_delete_cart_item(self):
        cart = Cart.objects.create(customer_id=101)
        item = CartItem.objects.create(cart=cart, product_type="book", book_id=1, quantity=2)

        res = self.client.delete(f"/carts/items/{item.id}/")
        self.assertEqual(res.status_code, 204)
        self.assertFalse(CartItem.objects.filter(pk=item.id).exists())

    def test_view_cart(self):
        cart = Cart.objects.create(customer_id=101)
        CartItem.objects.create(cart=cart, product_type="book", book_id=1, quantity=2)
        CartItem.objects.create(cart=cart, product_type="book", book_id=2, quantity=1)

        res = self.client.get("/carts/101/")
        self.assertEqual(res.status_code, 200)
        self.assertEqual(len(res.json()), 2)

    def test_view_empty_cart(self):
        Cart.objects.create(customer_id=101)

        res = self.client.get("/carts/101/")
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.json(), [])

    def test_clear_cart(self):
        cart = Cart.objects.create(customer_id=101)
        CartItem.objects.create(cart=cart, product_type="book", book_id=1, quantity=2)
        CartItem.objects.create(cart=cart, product_type="book", book_id=2, quantity=1)

        res = self.client.delete("/carts/101/clear/")
        self.assertEqual(res.status_code, 200)
        self.assertEqual(CartItem.objects.filter(cart=cart).count(), 0)

    def test_clear_nonexistent_cart(self):
        res = self.client.delete("/carts/9999/clear/")
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.json()["deleted"], 0)

    @patch("app.views.requests.get")
    def test_add_item_missing_book_id(self, mock_get):
        res = self.client.post(
            "/carts/items/",
            data=json.dumps({"customer_id": 101, "product_type": "book", "quantity": 1}),
            content_type="application/json",
        )
        self.assertEqual(res.status_code, 400)

    @patch("app.views.requests.get")
    def test_add_item_missing_variant_id(self, mock_get):
        res = self.client.post(
            "/carts/items/",
            data=json.dumps({"customer_id": 101, "product_type": "clothing", "quantity": 1}),
            content_type="application/json",
        )
        self.assertEqual(res.status_code, 400)

    def test_cart_item_not_found(self):
        res = self.client.patch(
            "/carts/items/9999/",
            data=json.dumps({"quantity": 5}),
            content_type="application/json",
        )
        self.assertEqual(res.status_code, 404)
