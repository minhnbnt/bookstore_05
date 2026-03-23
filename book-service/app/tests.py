import json

from django.test import TestCase

from .models import Book, StockLog


class BookServiceTests(TestCase):
    def test_create_and_list_books(self):
        payload = {
            "title": "Test Book",
            "author": "Author A",
            "price": "100000.00",
            "stock": 10,
            "search_name": "test book",
            "is_available": True,
        }
        res = self.client.post(
            "/books/",
            data=json.dumps(payload),
            content_type="application/json",
        )
        self.assertEqual(res.status_code, 201)
        data = res.json()
        self.assertEqual(data["title"], "Test Book")
        self.assertEqual(data["stock"], 10)

        res = self.client.get("/books/")
        self.assertEqual(res.status_code, 200)
        self.assertEqual(len(res.json()), 1)

    def test_get_book_detail(self):
        book = Book.objects.create(
            title="Django Book",
            author="Test Author",
            price="50000.00",
            stock=5,
        )
        res = self.client.get(f"/books/{book.id}/")
        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertEqual(data["title"], "Django Book")

    def test_update_book(self):
        book = Book.objects.create(
            title="Old Title",
            author="Author",
            price="100.00",
            stock=10,
        )
        payload = {"title": "New Title", "author": "New Author", "price": "150.00", "stock": 15}
        res = self.client.put(
            f"/books/{book.id}/",
            data=json.dumps(payload),
            content_type="application/json",
        )
        self.assertEqual(res.status_code, 200)
        book.refresh_from_db()
        self.assertEqual(book.title, "New Title")

    def test_delete_book(self):
        book = Book.objects.create(
            title="To Delete",
            author="Author",
            price="10.00",
            stock=1,
        )
        res = self.client.delete(f"/books/{book.id}/")
        self.assertEqual(res.status_code, 204)
        self.assertFalse(Book.objects.filter(pk=book.id).exists())

    def test_reduce_stock_creates_log(self):
        book = Book.objects.create(title="B", author="A", price="10.00", stock=8)

        res = self.client.patch(
            f"/books/{book.id}/",
            data=json.dumps({"reduce_stock": 3, "reason": "order"}),
            content_type="application/json",
        )
        self.assertEqual(res.status_code, 200)
        book.refresh_from_db()
        self.assertEqual(book.stock, 5)
        self.assertEqual(StockLog.objects.filter(book=book).count(), 1)
        log = StockLog.objects.get(book=book)
        self.assertEqual(log.delta, -3)
        self.assertEqual(log.reason, "order")

    def test_set_stock_creates_log(self):
        book = Book.objects.create(title="Test", author="A", price="10.00", stock=10)

        res = self.client.patch(
            f"/books/{book.id}/",
            data=json.dumps({"stock": 20, "reason": "restock"}),
            content_type="application/json",
        )
        self.assertEqual(res.status_code, 200)
        book.refresh_from_db()
        self.assertEqual(book.stock, 20)
        log = StockLog.objects.get(book=book)
        self.assertEqual(log.delta, 10)

    def test_restock_book(self):
        book = Book.objects.create(title="Test", author="A", price="10.00", stock=5)

        res = self.client.post(
            f"/books/{book.id}/stock/restock/",
            data=json.dumps({"quantity": 10, "reason": "restock"}),
            content_type="application/json",
        )
        self.assertEqual(res.status_code, 200)
        book.refresh_from_db()
        self.assertEqual(book.stock, 15)

    def test_get_stock(self):
        book = Book.objects.create(title="Test", author="A", price="10.00", stock=7)

        res = self.client.get(f"/books/{book.id}/stock/")
        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertEqual(data["stock"], 7)
        self.assertTrue(data["is_available"])

    def test_get_stock_logs(self):
        book = Book.objects.create(title="Test", author="A", price="10.00", stock=5)
        StockLog.objects.create(book=book, delta=5, reason="restock")
        StockLog.objects.create(book=book, delta=-2, reason="order")

        res = self.client.get(f"/books/{book.id}/stock/logs/")
        self.assertEqual(res.status_code, 200)
        logs = res.json()
        self.assertEqual(len(logs), 2)

    def test_toggle_availability(self):
        book = Book.objects.create(
            title="Test", author="A", price="10.00", stock=5, is_available=True
        )

        res = self.client.patch(
            f"/books/{book.id}/availability/",
            data=json.dumps({"is_available": False}),
            content_type="application/json",
        )
        self.assertEqual(res.status_code, 200)
        book.refresh_from_db()
        self.assertFalse(book.is_available)

    def test_invalid_reduce_stock(self):
        book = Book.objects.create(title="Test", author="A", price="10.00", stock=5)

        res = self.client.patch(
            f"/books/{book.id}/",
            data=json.dumps({"reduce_stock": -1}),
            content_type="application/json",
        )
        self.assertEqual(res.status_code, 400)

    def test_book_not_found(self):
        res = self.client.get("/books/9999/")
        self.assertEqual(res.status_code, 404)
