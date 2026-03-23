from django.db import models


class Cart(models.Model):
    customer_id = models.IntegerField()


class CartItem(models.Model):
    PRODUCT_TYPE_CHOICES = [
        ('book', 'Sách'),
        ('clothing', 'Quần Áo'),
    ]

    cart = models.ForeignKey(Cart, on_delete=models.CASCADE)
    product_type = models.CharField(max_length=20, choices=PRODUCT_TYPE_CHOICES, default='book')
    book_id = models.IntegerField(null=True, blank=True)
    variant_id = models.IntegerField(null=True, blank=True)
    quantity = models.IntegerField()
    added_at = models.DateTimeField(auto_now_add=True)
    unit_price = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)