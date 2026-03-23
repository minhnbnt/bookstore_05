import json

from django.test import TestCase
from django.utils import timezone
from datetime import timedelta

from .models import UserBehavior, RecommendationCache, SimilarBooks


class RecommenderAIServiceTests(TestCase):
    def test_record_user_behavior_event(self):
        payload = {
            "customer_id": 101,
            "book_id": 1,
            "event_type": "view",
            "value": 1.0,
        }
        res = self.client.post(
            "/events/",
            data=json.dumps(payload),
            content_type="application/json",
        )
        self.assertEqual(res.status_code, 201)
        self.assertTrue(UserBehavior.objects.filter(customer_id=101, book_id=1).exists())

    def test_get_personal_recommendations(self):
        UserBehavior.objects.create(customer_id=101, book_id=1, event_type="purchase")
        UserBehavior.objects.create(customer_id=102, book_id=1, event_type="purchase")
        UserBehavior.objects.create(customer_id=102, book_id=2, event_type="purchase")

        res = self.client.get("/recommend/101/")
        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertIn("book_ids", data)

    def test_get_personal_recommendations_no_interactions(self):
        res = self.client.get("/recommend/999/")
        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertIn("book_ids", data)

    def test_recommendation_cached(self):
        UserBehavior.objects.create(customer_id=1, book_id=1, event_type="purchase")
        RecommendationCache.objects.create(customer_id=1, book_ids=[2, 3])

        res = self.client.get("/recommend/1/")
        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertEqual(data["algorithm"], "simple_collab")

    def test_get_similar_books(self):
        UserBehavior.objects.create(customer_id=101, book_id=1, event_type="purchase")
        UserBehavior.objects.create(customer_id=102, book_id=1, event_type="purchase")
        UserBehavior.objects.create(customer_id=102, book_id=2, event_type="purchase")

        res = self.client.get("/recommend/similar/1/")
        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertIn("similar_ids", data)

    def test_similar_books_cached(self):
        SimilarBooks.objects.create(book_id=1, similar_ids=[2, 3, 4])

        res = self.client.get("/recommend/similar/1/")
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.json()["similar_ids"], [2, 3, 4])

    def test_get_trending_books(self):
        UserBehavior.objects.create(customer_id=101, book_id=1, event_type="purchase")
        UserBehavior.objects.create(customer_id=102, book_id=1, event_type="purchase")
        UserBehavior.objects.create(customer_id=103, book_id=2, event_type="purchase")

        res = self.client.get("/recommend/trending/")
        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertIn("trending_book_ids", data)
        self.assertEqual(data["period_days"], 30)

    def test_trending_books_no_purchases(self):
        res = self.client.get("/recommend/trending/")
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.json()["trending_book_ids"], [])

    def test_recompute_recommendations(self):
        UserBehavior.objects.create(customer_id=1, book_id=1, event_type="purchase")
        RecommendationCache.objects.create(customer_id=1, book_ids=[999])

        res = self.client.post("/recommend/recompute/1/")
        self.assertEqual(res.status_code, 200)

    def test_invalid_event_type(self):
        payload = {
            "customer_id": 101,
            "book_id": 1,
            "event_type": "invalid_type",
        }
        res = self.client.post(
            "/events/",
            data=json.dumps(payload),
            content_type="application/json",
        )
        self.assertEqual(res.status_code, 400)

    def test_missing_required_fields(self):
        payload = {"customer_id": 101}
        res = self.client.post(
            "/events/",
            data=json.dumps(payload),
            content_type="application/json",
        )
        self.assertEqual(res.status_code, 400)
