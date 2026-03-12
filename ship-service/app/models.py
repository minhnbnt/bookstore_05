import secrets

from django.db import models


class Shipment(models.Model):
    STATUS_CHOICES = [
        ('pending', 'Cho lay hang'),
        ('picked_up', 'Da lay hang'),
        ('in_transit', 'Dang van chuyen'),
        ('delivered', 'Da giao'),
        ('failed', 'Giao that bai'),
        ('returned', 'Da hoan hang'),
    ]
    order_id = models.IntegerField(unique=True)
    staff_id = models.IntegerField(null=True, blank=True)  # shipper
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    tracking_code = models.CharField(max_length=50, unique=True)
    estimated_date = models.DateField(null=True, blank=True)
    delivered_at = models.DateTimeField(null=True, blank=True)
    recipient_name = models.CharField(max_length=255)
    recipient_phone = models.CharField(max_length=20)
    address = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def save(self, *args, **kwargs):
        if not self.tracking_code:
            self.tracking_code = f"BN-{secrets.token_hex(6).upper()}"
        super().save(*args, **kwargs)

    def __str__(self):
        return f"Shipment {self.tracking_code} for Order #{self.order_id}"


class ShipmentLog(models.Model):
    shipment = models.ForeignKey(Shipment, on_delete=models.CASCADE, related_name='logs')
    status = models.CharField(max_length=20)
    location = models.CharField(max_length=255, blank=True)
    note = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.shipment.tracking_code}: {self.status}"