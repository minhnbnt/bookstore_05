import json

from django.test import TestCase

from .models import Payment, Refund


class PaymentServiceTests(TestCase):
    def test_create_payment(self):
        payload = {
            "order_id": 1,
            "customer_id": 101,
            "amount": "150000.00",
            "method": "cod",
            "status": "pending",
        }
        res = self.client.post(
            "/payments/",
            data=json.dumps(payload),
            content_type="application/json",
        )
        self.assertEqual(res.status_code, 201)
        data = res.json()
        self.assertEqual(data["order_id"], 1)
        self.assertEqual(data["status"], "pending")

    def test_list_payments(self):
        Payment.objects.create(order_id=1, customer_id=101, amount="100.00")
        Payment.objects.create(order_id=2, customer_id=102, amount="200.00")

        res = self.client.get("/payments/")
        self.assertEqual(res.status_code, 200)
        self.assertEqual(len(res.json()), 2)

    def test_get_payment_detail(self):
        payment = Payment.objects.create(
            order_id=1, customer_id=101, amount="150.00"
        )

        res = self.client.get(f"/payments/{payment.id}/")
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.json()["order_id"], 1)

    def test_get_payment_by_order(self):
        payment = Payment.objects.create(
            order_id=5, customer_id=101, amount="150.00"
        )

        res = self.client.get("/payments/order/5/")
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.json()["order_id"], 5)

    def test_confirm_payment(self):
        payment = Payment.objects.create(
            order_id=1, customer_id=101, amount="150.00", status="pending"
        )

        res = self.client.post(
            f"/payments/{payment.id}/confirm/",
            data=json.dumps({"transaction_id": "TXN-12345"}),
            content_type="application/json",
        )
        self.assertEqual(res.status_code, 200)
        payment.refresh_from_db()
        self.assertEqual(payment.status, "paid")
        self.assertIsNotNone(payment.paid_at)

    def test_confirm_non_pending_payment_fails(self):
        payment = Payment.objects.create(
            order_id=1, customer_id=101, amount="150.00", status="paid"
        )

        res = self.client.post(
            f"/payments/{payment.id}/confirm/",
            data=json.dumps({}),
            content_type="application/json",
        )
        self.assertEqual(res.status_code, 400)

    def test_request_refund(self):
        payment = Payment.objects.create(
            order_id=1, customer_id=101, amount="150.00", status="paid"
        )

        res = self.client.post(
            f"/payments/{payment.id}/refund/",
            data=json.dumps({"amount": "150.00", "reason": "Customer requested"}),
            content_type="application/json",
        )
        self.assertEqual(res.status_code, 201)
        payment.refresh_from_db()
        self.assertEqual(payment.status, "refunded")
        self.assertTrue(Refund.objects.filter(payment=payment).exists())

    def test_refund_unpaid_payment_fails(self):
        payment = Payment.objects.create(
            order_id=1, customer_id=101, amount="150.00", status="pending"
        )

        res = self.client.post(
            f"/payments/{payment.id}/refund/",
            data=json.dumps({"amount": "150.00", "reason": "Test"}),
            content_type="application/json",
        )
        self.assertEqual(res.status_code, 400)

    def test_refund_without_reason(self):
        payment = Payment.objects.create(
            order_id=1, customer_id=101, amount="150.00", status="paid"
        )

        res = self.client.post(
            f"/payments/{payment.id}/refund/",
            data=json.dumps({"amount": "150.00"}),
            content_type="application/json",
        )
        self.assertEqual(res.status_code, 400)

    def test_payment_webhook(self):
        res = self.client.post(
            "/payments/webhook/",
            data=json.dumps({"event": "payment_success", "order_id": 1}),
            content_type="application/json",
        )
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.json()["message"], "Webhook received")

    def test_payment_not_found(self):
        res = self.client.get("/payments/9999/")
        self.assertEqual(res.status_code, 404)

    def test_payment_by_order_not_found(self):
        res = self.client.get("/payments/order/9999/")
        self.assertEqual(res.status_code, 404)
