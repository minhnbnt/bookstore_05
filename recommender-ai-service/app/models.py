from django.db import models


class UserBehavior(models.Model):
    EVENT_TYPES = [
        ('view', 'Xem sach'),
        ('add_cart', 'Them vao gio'),
        ('purchase', 'Mua'),
        ('rate', 'Danh gia'),
    ]
    customer_id = models.IntegerField()
    book_id = models.IntegerField()
    event_type = models.CharField(max_length=20, choices=EVENT_TYPES)
    value = models.FloatField(default=1.0)  # rating value if event='rate'
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        indexes = [
            models.Index(
                fields=['customer_id', 'event_type'],
                name='app_userbeha_custome_idx',
            ),
            models.Index(
                fields=['book_id', 'event_type'],
                name='app_userbeha_book_id_idx',
            ),
        ]

    def __str__(self):
        return f"Event({self.customer_id}, {self.book_id}, {self.event_type})"


class RecommendationCache(models.Model):
    customer_id = models.IntegerField(unique=True)
    book_ids = models.JSONField(default=list)
    algorithm = models.CharField(max_length=50, default='simple_collab')
    computed_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"Recommendations for customer #{self.customer_id}"


class SimilarBooks(models.Model):
    book_id = models.IntegerField(unique=True)
    similar_ids = models.JSONField(default=list)
    computed_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"Similar books for #{self.book_id}"
