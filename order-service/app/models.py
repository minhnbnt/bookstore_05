from django.db import models


class Order(models.Model):
    STATUS_CHOICES = [
        ('pending', 'Cho xac nhan'),
        ('confirmed', 'Da xac nhan'),
        ('packing', 'Dang dong goi'),
        ('shipping', 'Dang giao hang'),
        ('delivered', 'Da giao'),
        ('cancelled', 'Da huy'),
        ('refunded', 'Da hoan tien'),
    ]
    customer_id = models.IntegerField()
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    total_amount = models.DecimalField(max_digits=12, decimal_places=2)
    shipping_address = models.JSONField(default=dict)
    note = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"Order #{self.id} - {self.status}"


class OrderItem(models.Model):
    PRODUCT_TYPE_CHOICES = [
        ('book', 'Sách'),
        ('clothing', 'Quần Áo'),
    ]

    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name='items')
    product_type = models.CharField(max_length=20, choices=PRODUCT_TYPE_CHOICES, default='book')

    book_id = models.IntegerField(null=True, blank=True)
    book_title = models.CharField(max_length=255, blank=True)
    book_author = models.CharField(max_length=255, blank=True)

    variant_id = models.IntegerField(null=True, blank=True)
    clothing_name = models.CharField(max_length=255, blank=True)
    clothing_size = models.CharField(max_length=10, blank=True)
    clothing_color = models.CharField(max_length=20, blank=True)
    clothing_material = models.CharField(max_length=50, blank=True)

    unit_price = models.DecimalField(max_digits=10, decimal_places=2)
    quantity = models.IntegerField()
    subtotal = models.DecimalField(max_digits=12, decimal_places=2)

    def __str__(self):
        name = self.book_title or self.clothing_name
        return f"{name} x{self.quantity}"


class OrderStatusLog(models.Model):
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name='logs')
    old_status = models.CharField(max_length=20)
    new_status = models.CharField(max_length=20)
    changed_by = models.CharField(max_length=50)  # 'system', 'staff:<id>', 'customer'
    note = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Order #{self.order_id}: {self.old_status} -> {self.new_status}"