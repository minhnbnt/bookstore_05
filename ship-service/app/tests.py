import json

from django.test import TestCase

from .models import Shipment, ShipmentLog


class ShipmentServiceTests(TestCase):
    def test_create_shipment(self):
        payload = {
            "order_id": 1,
            "recipient_name": "John Doe",
            "recipient_phone": "0123456789",
            "address": "123 Main St, District 1, HCMC",
        }
        res = self.client.post(
            "/shipments/",
            data=json.dumps(payload),
            content_type="application/json",
        )
        self.assertEqual(res.status_code, 201)
        data = res.json()
        self.assertEqual(data["order_id"], 1)
        self.assertIsNotNone(data["tracking_code"])
        self.assertTrue(data["tracking_code"].startswith("BN-"))

    def test_create_shipment_duplicate_order(self):
        Shipment.objects.create(
            order_id=1,
            recipient_name="John Doe",
            recipient_phone="0123456789",
            address="123 Main St",
        )

        payload = {"order_id": 1, "recipient_name": "Jane Doe"}
        res = self.client.post(
            "/shipments/",
            data=json.dumps(payload),
            content_type="application/json",
        )
        self.assertEqual(res.status_code, 200)

    def test_get_shipment_detail(self):
        shipment = Shipment.objects.create(
            order_id=1,
            recipient_name="John Doe",
            recipient_phone="0123456789",
            address="123 Main St",
        )

        res = self.client.get(f"/shipments/{shipment.id}/")
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.json()["order_id"], 1)

    def test_get_shipment_by_order(self):
        shipment = Shipment.objects.create(
            order_id=5,
            recipient_name="John Doe",
            recipient_phone="0123456789",
            address="123 Main St",
        )

        res = self.client.get("/shipments/order/5/")
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.json()["id"], shipment.id)

    def test_update_shipment_status(self):
        shipment = Shipment.objects.create(
            order_id=1,
            recipient_name="John Doe",
            recipient_phone="0123456789",
            address="123 Main St",
        )

        res = self.client.patch(
            f"/shipments/{shipment.id}/status/",
            data=json.dumps({"status": "picked_up", "location": "Warehouse"}),
            content_type="application/json",
        )
        self.assertEqual(res.status_code, 200)
        shipment.refresh_from_db()
        self.assertEqual(shipment.status, "picked_up")
        self.assertEqual(ShipmentLog.objects.filter(shipment=shipment).count(), 1)

    def test_update_shipment_to_delivered(self):
        shipment = Shipment.objects.create(
            order_id=1,
            recipient_name="John Doe",
            recipient_phone="0123456789",
            address="123 Main St",
            status="in_transit",
        )

        res = self.client.patch(
            f"/shipments/{shipment.id}/status/",
            data=json.dumps({"status": "delivered"}),
            content_type="application/json",
        )
        self.assertEqual(res.status_code, 200)
        shipment.refresh_from_db()
        self.assertEqual(shipment.status, "delivered")
        self.assertIsNotNone(shipment.delivered_at)

    def test_update_shipment_invalid_status(self):
        shipment = Shipment.objects.create(
            order_id=1,
            recipient_name="John Doe",
            recipient_phone="0123456789",
            address="123 Main St",
        )

        res = self.client.patch(
            f"/shipments/{shipment.id}/status/",
            data=json.dumps({"status": "invalid_status"}),
            content_type="application/json",
        )
        self.assertEqual(res.status_code, 400)

    def test_track_shipment(self):
        shipment = Shipment.objects.create(
            order_id=1,
            recipient_name="John Doe",
            recipient_phone="0123456789",
            address="123 Main St",
        )
        ShipmentLog.objects.create(shipment=shipment, status="pending")
        ShipmentLog.objects.create(shipment=shipment, status="picked_up")

        res = self.client.get(f"/shipments/{shipment.id}/track/")
        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertEqual(data["tracking_code"], shipment.tracking_code)
        self.assertEqual(len(data["logs"]), 2)

    def test_assign_shipper(self):
        shipment = Shipment.objects.create(
            order_id=1,
            recipient_name="John Doe",
            recipient_phone="0123456789",
            address="123 Main St",
        )

        res = self.client.patch(
            f"/shipments/{shipment.id}/assign/",
            data=json.dumps({"staff_id": 5}),
            content_type="application/json",
        )
        self.assertEqual(res.status_code, 200)
        shipment.refresh_from_db()
        self.assertEqual(shipment.staff_id, 5)

    def test_assign_shipper_missing_staff_id(self):
        shipment = Shipment.objects.create(
            order_id=1,
            recipient_name="John Doe",
            recipient_phone="0123456789",
            address="123 Main St",
        )

        res = self.client.patch(
            f"/shipments/{shipment.id}/assign/",
            data=json.dumps({}),
            content_type="application/json",
        )
        self.assertEqual(res.status_code, 400)

    def test_shipment_not_found(self):
        res = self.client.get("/shipments/9999/")
        self.assertEqual(res.status_code, 404)

    def test_shipment_by_order_not_found(self):
        res = self.client.get("/shipments/order/9999/")
        self.assertEqual(res.status_code, 404)
