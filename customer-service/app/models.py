import hashlib
import secrets

from django.db import models
from django.utils import timezone


class Customer(models.Model):
    name = models.CharField(max_length=255)
    email = models.EmailField(unique=True)
    password_hash = models.CharField(max_length=255, default="")

    def set_password(self, raw_password):
        self.password_hash = hashlib.sha256(raw_password.encode()).hexdigest()

    def check_password(self, raw_password):
        return self.password_hash == hashlib.sha256(raw_password.encode()).hexdigest()

    def __str__(self):
        return self.name


class CustomerAddress(models.Model):
    customer = models.ForeignKey(Customer, on_delete=models.CASCADE, related_name='addresses')
    label = models.CharField(max_length=100)  # 'Nhà', 'Văn phòng'
    full_name = models.CharField(max_length=255)
    phone = models.CharField(max_length=20)
    street = models.TextField()
    district = models.CharField(max_length=100)
    city = models.CharField(max_length=100)
    is_default = models.BooleanField(default=False)

    def __str__(self):
        return f"{self.label} - {self.full_name}"


class CustomerToken(models.Model):
    customer = models.ForeignKey(Customer, on_delete=models.CASCADE, related_name='tokens')
    token = models.CharField(max_length=255, unique=True)
    expires_at = models.DateTimeField()
    created_at = models.DateTimeField(auto_now_add=True)

    @classmethod
    def create_for_customer(cls, customer, hours=168):
        token = secrets.token_hex(32)
        expires_at = timezone.now() + timezone.timedelta(hours=hours)
        return cls.objects.create(customer=customer, token=token, expires_at=expires_at)

    @property
    def is_expired(self):
        return timezone.now() > self.expires_at

    def __str__(self):
        return f"Token for {self.customer.name}"