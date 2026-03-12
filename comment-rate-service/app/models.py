from django.db import models


class Review(models.Model):
    book_id = models.IntegerField()
    customer_id = models.IntegerField()
    order_id = models.IntegerField()
    rating = models.IntegerField()  # 1-5
    title = models.CharField(max_length=200, blank=True)
    body = models.TextField(blank=True)
    is_verified = models.BooleanField(default=True)
    is_visible = models.BooleanField(default=True)
    helpful_count = models.IntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        unique_together = ('book_id', 'customer_id', 'order_id')

    def __str__(self):
        return f"Review by customer #{self.customer_id} for book #{self.book_id}"


class ReviewHelpful(models.Model):
    review = models.ForeignKey(Review, on_delete=models.CASCADE, related_name='helpful_votes')
    customer_id = models.IntegerField()

    class Meta:
        unique_together = ('review', 'customer_id')


class BookRatingSummary(models.Model):
    book_id = models.IntegerField(unique=True)
    avg_rating = models.FloatField(default=0)
    total_reviews = models.IntegerField(default=0)
    rating_1 = models.IntegerField(default=0)
    rating_2 = models.IntegerField(default=0)
    rating_3 = models.IntegerField(default=0)
    rating_4 = models.IntegerField(default=0)
    rating_5 = models.IntegerField(default=0)
    updated_at = models.DateTimeField(auto_now=True)

    def recalculate(self):
        reviews = Review.objects.filter(book_id=self.book_id, is_visible=True)
        self.total_reviews = reviews.count()
        if self.total_reviews > 0:
            self.avg_rating = reviews.aggregate(models.Avg('rating'))['rating__avg'] or 0
        else:
            self.avg_rating = 0
        self.rating_1 = reviews.filter(rating=1).count()
        self.rating_2 = reviews.filter(rating=2).count()
        self.rating_3 = reviews.filter(rating=3).count()
        self.rating_4 = reviews.filter(rating=4).count()
        self.rating_5 = reviews.filter(rating=5).count()
        self.save()

    def __str__(self):
        return f"Rating summary for book #{self.book_id}: {self.avg_rating:.1f}"