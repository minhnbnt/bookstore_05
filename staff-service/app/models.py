import hashlib
import secrets

from django.db import models
from django.utils import timezone


class Staff(models.Model):
    ROLE_CHOICES = [
        ('warehouse', 'Kho hàng'),
        ('support', 'Hỗ trợ'),
        ('shipper', 'Giao hàng'),
    ]
    name = models.CharField(max_length=255)
    email = models.EmailField(unique=True)
    password_hash = models.CharField(max_length=255)
    role = models.CharField(max_length=50, choices=ROLE_CHOICES, default='support')
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def set_password(self, raw_password):
        self.password_hash = hashlib.sha256(raw_password.encode()).hexdigest()

    def check_password(self, raw_password):
        return self.password_hash == hashlib.sha256(raw_password.encode()).hexdigest()

    def __str__(self):
        return f"{self.name} ({self.role})"


class StaffSession(models.Model):
    staff = models.ForeignKey(Staff, on_delete=models.CASCADE, related_name='sessions')
    token = models.CharField(max_length=255, unique=True)
    expires_at = models.DateTimeField()
    created_at = models.DateTimeField(auto_now_add=True)

    @classmethod
    def create_for_staff(cls, staff, hours=24):
        token = secrets.token_hex(32)
        expires_at = timezone.now() + timezone.timedelta(hours=hours)
        return cls.objects.create(staff=staff, token=token, expires_at=expires_at)

    @property
    def is_expired(self):
        return timezone.now() > self.expires_at

    def __str__(self):
        return f"Session for {self.staff.name} (expires {self.expires_at})"