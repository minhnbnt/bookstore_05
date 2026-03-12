from django.db import models


class Payment(models.Model):
    METHOD_CHOICES = [
        ('cod', 'Tien mat'),
        ('bank', 'Chuyen khoan'),
        ('momo', 'MoMo'),
        ('vnpay', 'VNPay'),
    ]
    STATUS_CHOICES = [
        ('pending', 'Cho thanh toan'),
        ('paid', 'Da thanh toan'),
        ('failed', 'That bai'),
        ('refunded', 'Da hoan tien'),
    ]

    order_id = models.IntegerField(unique=True)
    customer_id = models.IntegerField()
    amount = models.DecimalField(max_digits=12, decimal_places=2)
    method = models.CharField(max_length=20, choices=METHOD_CHOICES, default='cod')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    transaction_id = models.CharField(max_length=255, blank=True)
    paid_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"Payment for Order #{self.order_id} - {self.status}"


class Refund(models.Model):
    STATUS_CHOICES = [
        ('pending', 'Cho xu ly'),
        ('approved', 'Da duyet'),
        ('rejected', 'Tu choi'),
        ('completed', 'Hoan thanh'),
    ]

    payment = models.ForeignKey(Payment, on_delete=models.CASCADE, related_name='refunds')
    amount = models.DecimalField(max_digits=12, decimal_places=2)
    reason = models.TextField()
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Refund for Payment #{self.payment_id} - {self.status}"