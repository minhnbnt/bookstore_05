import json

from django.test import TestCase

from .models import Category, Tag, BookCatalog


class CatalogServiceTests(TestCase):
    def test_create_and_list_categories(self):
        payload = {"name": "Science", "description": "Science books", "slug": "science"}
        res = self.client.post(
            "/categories/",
            data=json.dumps(payload),
            content_type="application/json",
        )
        self.assertEqual(res.status_code, 201)
        data = res.json()
        self.assertEqual(data["name"], "Science")
        self.assertEqual(data["slug"], "science")

    def test_list_categories(self):
        Category.objects.create(name="Fiction", description="Fiction books")
        Category.objects.create(name="Non-Fiction", description="Non-fiction books")

        res = self.client.get("/categories/")
        self.assertEqual(res.status_code, 200)
        self.assertEqual(len(res.json()), 2)

    def test_list_tags(self):
        Tag.objects.create(name="Bestseller")
        Tag.objects.create(name="New Release")

        res = self.client.get("/tags/")
        self.assertEqual(res.status_code, 200)
        self.assertEqual(len(res.json()), 2)

    def test_create_and_list_book_catalog(self):
        category = Category.objects.create(name="Tech", description="Tech books")
        tag = Tag.objects.create(name="Programming")

        payload = {
            "book_id": 1,
            "category": category.id,
            "tags": [tag.id],
            "cover_id": "12345",
            "language": "en",
            "pages": 200,
            "publisher": "Tech Publisher",
            "isbn": "978-3-16-148410-0",
            "description": "Test description",
        }
        res = self.client.post(
            "/catalog/books/",
            data=json.dumps(payload),
            content_type="application/json",
        )
        self.assertEqual(res.status_code, 201)
        data = res.json()
        self.assertEqual(data["book_id"], 1)
        self.assertEqual(data["category_name"], "Tech")

    def test_list_book_catalogs(self):
        BookCatalog.objects.create(book_id=1, language="en")
        BookCatalog.objects.create(book_id=2, language="vi")

        res = self.client.get("/catalog/books/")
        self.assertEqual(res.status_code, 200)
        self.assertEqual(len(res.json()), 2)

    def test_get_book_catalog_detail(self):
        catalog = BookCatalog.objects.create(book_id=10, language="en")

        res = self.client.get(f"/catalog/books/{catalog.book_id}/")
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.json()["book_id"], 10)

    def test_update_book_catalog(self):
        category = Category.objects.create(name="History", description="History books")
        catalog = BookCatalog.objects.create(book_id=5, language="en")

        res = self.client.put(
            f"/catalog/books/{catalog.book_id}/",
            data=json.dumps({"category": category.id, "language": "vi", "book_id": 5}),
            content_type="application/json",
        )
        self.assertEqual(res.status_code, 200)
        catalog.refresh_from_db()
        self.assertEqual(catalog.language, "vi")

    def test_delete_book_catalog(self):
        catalog = BookCatalog.objects.create(book_id=20)

        res = self.client.delete(f"/catalog/books/{catalog.book_id}/")
        self.assertEqual(res.status_code, 204)
        self.assertFalse(BookCatalog.objects.filter(book_id=20).exists())

    def test_category_slug_generation(self):
        category = Category.objects.create(name="Science Fiction")
        self.assertEqual(category.slug, "science-fiction")

    def test_tag_slug_generation(self):
        tag = Tag.objects.create(name="Must Read")
        self.assertEqual(tag.slug, "must-read")

    def test_book_catalog_not_found(self):
        res = self.client.get("/catalog/books/9999/")
        self.assertEqual(res.status_code, 404)

    def test_category_not_found(self):
        res = self.client.get("/categories/nonexistent/books/")
        self.assertEqual(res.status_code, 404)
