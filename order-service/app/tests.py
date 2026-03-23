import json
from decimal import Decimal
from unittest.mock import patch, MagicMock

from django.test import TestCase

from .models import Order, OrderItem, OrderStatusLog


class OrderServiceTests(TestCase):
    def test_list_orders(self):
        Order.objects.create(customer_id=1, total_amount=Decimal("100.00"))
        Order.objects.create(customer_id=2, total_amount=Decimal("200.00"))

        res = self.client.get("/orders/")
        self.assertEqual(res.status_code, 200)
        self.assertEqual(len(res.json()), 2)

    def test_get_order_detail(self):
        order = Order.objects.create(
            customer_id=1, total_amount=Decimal("150.00"), status="pending"
        )

        res = self.client.get(f"/orders/{order.id}/")
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.json()["id"], order.id)

    def test_get_customer_orders(self):
        Order.objects.create(customer_id=1, total_amount=Decimal("100.00"))
        Order.objects.create(customer_id=1, total_amount=Decimal("200.00"))
        Order.objects.create(customer_id=2, total_amount=Decimal("50.00"))

        res = self.client.get("/orders/customer/1/")
        self.assertEqual(res.status_code, 200)
        self.assertEqual(len(res.json()), 2)

    def test_update_order_status(self):
        order = Order.objects.create(
            customer_id=1, total_amount=Decimal("100.00"), status="pending"
        )

        res = self.client.patch(
            f"/orders/{order.id}/status/",
            data=json.dumps({"status": "confirmed", "changed_by": "staff:1"}),
            content_type="application/json",
        )
        self.assertEqual(res.status_code, 200)
        order.refresh_from_db()
        self.assertEqual(order.status, "confirmed")
        self.assertEqual(OrderStatusLog.objects.filter(order=order).count(), 1)

    def test_update_order_invalid_status(self):
        order = Order.objects.create(
            customer_id=1, total_amount=Decimal("100.00"), status="pending"
        )

        res = self.client.patch(
            f"/orders/{order.id}/status/",
            data=json.dumps({"status": "invalid_status"}),
            content_type="application/json",
        )
        self.assertEqual(res.status_code, 400)

    def test_cancel_pending_order(self):
        order = Order.objects.create(
            customer_id=1, total_amount=Decimal("100.00"), status="pending"
        )

        res = self.client.post(
            f"/orders/{order.id}/cancel/",
            data=json.dumps({"changed_by": "customer"}),
            content_type="application/json",
        )
        self.assertEqual(res.status_code, 200)
        order.refresh_from_db()
        self.assertEqual(order.status, "cancelled")

    def test_cancel_non_pending_order_fails(self):
        order = Order.objects.create(
            customer_id=1, total_amount=Decimal("100.00"), status="confirmed"
        )

        res = self.client.post(
            f"/orders/{order.id}/cancel/",
            data=json.dumps({}),
            content_type="application/json",
        )
        self.assertEqual(res.status_code, 400)

    def test_get_order_logs(self):
        order = Order.objects.create(
            customer_id=1, total_amount=Decimal("100.00"), status="pending"
        )
        OrderStatusLog.objects.create(
            order=order, old_status="", new_status="pending", changed_by="system"
        )
        OrderStatusLog.objects.create(
            order=order, old_status="pending", new_status="confirmed", changed_by="staff:1"
        )

        res = self.client.get(f"/orders/{order.id}/logs/")
        self.assertEqual(res.status_code, 200)
        self.assertEqual(len(res.json()), 2)

    def test_order_not_found(self):
        res = self.client.get("/orders/9999/")
        self.assertEqual(res.status_code, 404)

    @patch("app.views.requests.get")
    @patch("app.views.requests.patch")
    @patch("app.views.requests.post")
    def test_create_order_from_book(self, mock_post, mock_patch, mock_get):
        def mock_get_side_effect(url, *args, **kwargs):
            if "book-service" in url:
                return MagicMock(
                    status_code=200,
                    json=MagicMock(return_value={
                        "id": 1, "title": "Test Book", "author": "Author",
                        "price": "100000.00", "stock": 10
                    })
                )
            return MagicMock(status_code=404)

        mock_get.side_effect = mock_get_side_effect
        mock_patch.return_value = MagicMock(status_code=200)
        mock_post.return_value = MagicMock(status_code=201)

        payload = {
            "customer_id": 1,
            "shipping_address": {"street": "123 Main", "city": "HCMC"},
            "items": [
                {"product_type": "book", "book_id": 1, "quantity": 2}
            ]
        }
        res = self.client.post(
            "/orders/",
            data=json.dumps(payload),
            content_type="application/json",
        )
        self.assertEqual(res.status_code, 201)
        self.assertEqual(Order.objects.count(), 1)
        self.assertEqual(OrderItem.objects.count(), 1)

    @patch("app.views.requests.get")
    @patch("app.views.requests.patch")
    @patch("app.views.requests.post")
    def test_create_order_insufficient_stock(self, mock_post, mock_patch, mock_get):
        def mock_get_side_effect(url, *args, **kwargs):
            if "book-service" in url:
                return MagicMock(
                    status_code=200,
                    json=MagicMock(return_value={
                        "id": 1, "title": "Test Book", "author": "Author",
                        "price": "100000.00", "stock": 1
                    })
                )
            return MagicMock(status_code=404)

        mock_get.side_effect = mock_get_side_effect

        payload = {
            "customer_id": 1,
            "items": [
                {"product_type": "book", "book_id": 1, "quantity": 5}
            ]
        }
        res = self.client.post(
            "/orders/",
            data=json.dumps(payload),
            content_type="application/json",
        )
        self.assertEqual(res.status_code, 400)
        self.assertIn("errors", res.json())

    def test_create_order_empty_items(self):
        payload = {
            "customer_id": 1,
            "items": []
        }
        res = self.client.post(
            "/orders/",
            data=json.dumps(payload),
            content_type="application/json",
        )
        self.assertEqual(res.status_code, 400)

    @patch("app.views.requests.get")
    def test_create_order_book_not_found(self, mock_get):
        mock_get.return_value = MagicMock(status_code=404)

        payload = {
            "customer_id": 1,
            "items": [
                {"product_type": "book", "book_id": 999, "quantity": 1}
            ]
        }
        res = self.client.post(
            "/orders/",
            data=json.dumps(payload),
            content_type="application/json",
        )
        self.assertEqual(res.status_code, 400)
