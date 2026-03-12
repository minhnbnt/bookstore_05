from django.db import models


class Book(models.Model):
    title = models.CharField(max_length=255)
    author = models.CharField(max_length=255)
    price = models.DecimalField(max_digits=10, decimal_places=2)
    stock = models.IntegerField()
    search_name = models.CharField(
        max_length=255,
        blank=True,
        default='',
        help_text="Tên tìm kiếm bằng tiếng Anh/ASCII dùng để tra cứu bìa sách trên Open Library",
    )
    is_available = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.title


class StockLog(models.Model):
    book = models.ForeignKey(Book, on_delete=models.CASCADE, related_name='stock_logs')
    delta = models.IntegerField()  # +N for restock, -N for orders
    reason = models.CharField(max_length=100)  # 'order', 'restock', 'adjustment'
    reference_id = models.IntegerField(null=True, blank=True)  # order_id if reason='order'
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"StockLog(book={self.book_id}, delta={self.delta}, reason={self.reason})"