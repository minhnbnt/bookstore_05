import json

from django.test import TestCase

from .models import Review, ReviewHelpful, BookRatingSummary


class CommentRateServiceTests(TestCase):
    def test_create_review(self):
        payload = {
            "book_id": 1,
            "customer_id": 101,
            "order_id": 1,
            "rating": 5,
            "title": "Great book!",
            "body": "Very informative and well-written.",
        }
        res = self.client.post(
            "/reviews/",
            data=json.dumps(payload),
            content_type="application/json",
        )
        self.assertEqual(res.status_code, 201)
        data = res.json()
        self.assertEqual(data["rating"], 5)

    def test_duplicate_review_fails(self):
        Review.objects.create(
            book_id=1, customer_id=101, order_id=1, rating=4
        )
        payload = {
            "book_id": 1,
            "customer_id": 101,
            "order_id": 1,
            "rating": 5,
        }
        res = self.client.post(
            "/reviews/",
            data=json.dumps(payload),
            content_type="application/json",
        )
        self.assertEqual(res.status_code, 400)

    def test_list_reviews_for_book(self):
        Review.objects.create(book_id=1, customer_id=101, order_id=1, rating=5)
        Review.objects.create(book_id=1, customer_id=102, order_id=2, rating=4)
        Review.objects.create(book_id=2, customer_id=101, order_id=3, rating=3)

        res = self.client.get("/reviews/books/1/")
        self.assertEqual(res.status_code, 200)
        self.assertEqual(len(res.json()), 2)

    def test_get_review_detail(self):
        review = Review.objects.create(
            book_id=1, customer_id=101, order_id=1, rating=4, title="Good"
        )

        res = self.client.get(f"/reviews/{review.id}/")
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.json()["rating"], 4)

    def test_update_review(self):
        review = Review.objects.create(
            book_id=1, customer_id=101, order_id=1, rating=3
        )

        res = self.client.put(
            f"/reviews/{review.id}/",
            data=json.dumps({"rating": 5, "title": "Updated"}),
            content_type="application/json",
        )
        self.assertEqual(res.status_code, 200)
        review.refresh_from_db()
        self.assertEqual(review.rating, 5)

    def test_delete_review(self):
        review = Review.objects.create(
            book_id=1, customer_id=101, order_id=1, rating=4
        )

        res = self.client.delete(f"/reviews/{review.id}/")
        self.assertEqual(res.status_code, 204)
        self.assertFalse(Review.objects.filter(pk=review.id).exists())

    def test_toggle_review_visibility(self):
        review = Review.objects.create(
            book_id=1, customer_id=101, order_id=1, rating=4, is_visible=True
        )

        res = self.client.patch(
            f"/reviews/{review.id}/visibility/",
            data=json.dumps({"is_visible": False}),
            content_type="application/json",
        )
        self.assertEqual(res.status_code, 200)
        review.refresh_from_db()
        self.assertFalse(review.is_visible)

    def test_toggle_helpful_vote(self):
        review = Review.objects.create(
            book_id=1, customer_id=101, order_id=1, rating=4
        )

        res = self.client.post(
            f"/reviews/{review.id}/helpful/",
            data=json.dumps({"customer_id": 102}),
            content_type="application/json",
        )
        self.assertEqual(res.status_code, 200)
        review.refresh_from_db()
        self.assertEqual(review.helpful_count, 1)
        self.assertTrue(res.json()["is_helpful"])

    def test_remove_helpful_vote(self):
        review = Review.objects.create(
            book_id=1, customer_id=101, order_id=1, rating=4, helpful_count=1
        )
        ReviewHelpful.objects.create(review=review, customer_id=102)

        res = self.client.post(
            f"/reviews/{review.id}/helpful/",
            data=json.dumps({"customer_id": 102}),
            content_type="application/json",
        )
        self.assertEqual(res.status_code, 200)
        review.refresh_from_db()
        self.assertEqual(review.helpful_count, 0)
        self.assertFalse(res.json()["is_helpful"])

    def test_get_book_rating_summary(self):
        Review.objects.create(book_id=1, customer_id=101, order_id=1, rating=5, is_visible=True)
        Review.objects.create(book_id=1, customer_id=102, order_id=2, rating=4, is_visible=True)
        Review.objects.create(book_id=1, customer_id=103, order_id=3, rating=3, is_visible=True)

        summary, _ = BookRatingSummary.objects.get_or_create(book_id=1)
        summary.recalculate()

        res = self.client.get("/ratings/1/")
        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertEqual(data["avg_rating"], 4.0)
        self.assertEqual(data["total_reviews"], 3)

    def test_rating_summary_recalculates_on_delete(self):
        Review.objects.create(book_id=1, customer_id=101, order_id=1, rating=5)
        review2 = Review.objects.create(book_id=1, customer_id=102, order_id=2, rating=4)

        res = self.client.delete(f"/reviews/{review2.id}/")
        self.assertEqual(res.status_code, 204)

        res = self.client.get("/ratings/1/")
        data = res.json()
        self.assertEqual(data["total_reviews"], 1)
        self.assertEqual(data["avg_rating"], 5.0)

    def test_review_not_found(self):
        res = self.client.get("/reviews/9999/")
        self.assertEqual(res.status_code, 404)

    def test_invalid_rating_value(self):
        payload = {
            "book_id": 1,
            "customer_id": 101,
            "order_id": 1,
            "rating": 6,
        }
        res = self.client.post(
            "/reviews/",
            data=json.dumps(payload),
            content_type="application/json",
        )
        self.assertEqual(res.status_code, 400)
