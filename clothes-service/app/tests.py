import json

from django.test import TestCase

from .models import ClothingCategory, ClothingItem, ClothingVariant, StockLog


class ClothingServiceTests(TestCase):
    def test_create_and_list_categories(self):
        payload = {"name": "T-Shirts", "description": "Cotton t-shirts", "slug": "t-shirts"}
        res = self.client.post(
            "/clothes/categories/",
            data=json.dumps(payload),
            content_type="application/json",
        )
        self.assertEqual(res.status_code, 201)
        data = res.json()
        self.assertEqual(data["name"], "T-Shirts")
        self.assertEqual(data["slug"], "t-shirts")

    def test_list_categories(self):
        ClothingCategory.objects.create(name="TestCat1", description="Test 1", slug="testcat1")
        ClothingCategory.objects.create(name="TestCat2", description="Test 2", slug="testcat2")

        res = self.client.get("/clothes/categories/")
        self.assertEqual(res.status_code, 200)
        categories = res.json()
        test_cats = [c for c in categories if c['slug'] in ['testcat1', 'testcat2']]
        self.assertEqual(len(test_cats), 2)

    def test_get_category_detail(self):
        category = ClothingCategory.objects.create(name="Dresses", slug="dresses")

        res = self.client.get(f"/clothes/categories/{category.slug}/")
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.json()["name"], "Dresses")

    def test_create_and_list_clothing_items(self):
        category = ClothingCategory.objects.create(name="T-Shirts")

        payload = {
            "name": "Basic T-Shirt",
            "category": category.id,
            "price": "150000.00",
            "material": "cotton",
            "description": "Comfortable cotton t-shirt",
            "is_available": True,
        }
        res = self.client.post(
            "/clothes/",
            data=json.dumps(payload),
            content_type="application/json",
        )
        self.assertEqual(res.status_code, 201)
        data = res.json()
        self.assertEqual(data["name"], "Basic T-Shirt")

    def test_list_clothing_items(self):
        item1 = ClothingItem.objects.create(name="Item 1", price="100.00", material="cotton")
        item2 = ClothingItem.objects.create(name="Item 2", price="200.00", material="denim")

        res = self.client.get("/clothes/")
        self.assertEqual(res.status_code, 200)
        self.assertEqual(len(res.json()), 2)

    def test_get_clothing_item_detail(self):
        item = ClothingItem.objects.create(name="Test Item", price="50.00", material="cotton")

        res = self.client.get(f"/clothes/{item.id}/")
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.json()["name"], "Test Item")

    def test_update_clothing_item(self):
        item = ClothingItem.objects.create(name="Old Name", price="50.00", material="cotton")

        res = self.client.put(
            f"/clothes/{item.id}/",
            data=json.dumps({"name": "New Name", "price": "75.00"}),
            content_type="application/json",
        )
        self.assertEqual(res.status_code, 200)
        item.refresh_from_db()
        self.assertEqual(item.name, "New Name")

    def test_delete_clothing_item(self):
        item = ClothingItem.objects.create(name="To Delete", price="10.00", material="cotton")

        res = self.client.delete(f"/clothes/{item.id}/")
        self.assertEqual(res.status_code, 204)
        self.assertFalse(ClothingItem.objects.filter(pk=item.id).exists())

    def test_toggle_item_availability(self):
        item = ClothingItem.objects.create(
            name="Test Item", price="50.00", material="cotton", is_available=True
        )

        res = self.client.patch(
            f"/clothes/{item.id}/availability/",
            data=json.dumps({"is_available": False}),
            content_type="application/json",
        )
        self.assertEqual(res.status_code, 200)
        item.refresh_from_db()
        self.assertFalse(item.is_available)

    def test_create_variant_for_item(self):
        item = ClothingItem.objects.create(name="T-Shirt", price="100.00", material="cotton")

        payload = {"size": "M", "color": "blue", "stock": 10, "sku": "TS-M-BL-001"}
        res = self.client.post(
            f"/clothes/{item.id}/variants/",
            data=json.dumps(payload),
            content_type="application/json",
        )
        self.assertEqual(res.status_code, 201)
        data = res.json()
        self.assertEqual(data["size"], "M")
        self.assertEqual(data["color"], "blue")

    def test_list_variants(self):
        item = ClothingItem.objects.create(name="Test", price="50.00", material="cotton")
        ClothingVariant.objects.create(clothing_item=item, size="S", color="red", stock=5, sku="T-S-R")
        ClothingVariant.objects.create(clothing_item=item, size="M", color="red", stock=3, sku="T-M-R")

        res = self.client.get(f"/clothes/{item.id}/variants/")
        self.assertEqual(res.status_code, 200)
        self.assertEqual(len(res.json()), 2)

    def test_get_variant_detail(self):
        item = ClothingItem.objects.create(name="Test", price="50.00", material="cotton")
        variant = ClothingVariant.objects.create(
            clothing_item=item, size="L", color="black", stock=2, sku="T-L-BK"
        )

        res = self.client.get(f"/clothes/{item.id}/variants/{variant.id}/")
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.json()["size"], "L")

    def test_update_variant(self):
        item = ClothingItem.objects.create(name="Test", price="50.00", material="cotton")
        variant = ClothingVariant.objects.create(
            clothing_item=item, size="S", color="white", stock=5, sku="T-S-WH"
        )

        res = self.client.put(
            f"/clothes/{item.id}/variants/{variant.id}/",
            data=json.dumps({"stock": 10, "size": "S", "color": "white", "sku": "T-S-WH", "clothing_item": item.id}),
            content_type="application/json",
        )
        self.assertEqual(res.status_code, 200)
        variant.refresh_from_db()
        self.assertEqual(variant.stock, 10)

    def test_delete_variant(self):
        item = ClothingItem.objects.create(name="Test", price="50.00", material="cotton")
        variant = ClothingVariant.objects.create(
            clothing_item=item, size="S", color="green", stock=1, sku="T-S-GR"
        )

        res = self.client.delete(f"/clothes/{item.id}/variants/{variant.id}/")
        self.assertEqual(res.status_code, 204)
        self.assertFalse(ClothingVariant.objects.filter(pk=variant.id).exists())

    def test_get_variant_by_id(self):
        item = ClothingItem.objects.create(name="Shirt", price="200.00", material="cotton")
        variant = ClothingVariant.objects.create(
            clothing_item=item, size="XL", color="navy", stock=5, sku="SH-XL-NV"
        )

        res = self.client.get(f"/clothes/variants/{variant.id}/")
        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertEqual(data["size"], "XL")
        self.assertEqual(data["clothing_name"], "Shirt")

    def test_restock_variant(self):
        item = ClothingItem.objects.create(name="Test", price="50.00", material="cotton")
        variant = ClothingVariant.objects.create(
            clothing_item=item, size="M", color="red", stock=5, sku="T-M-R"
        )

        res = self.client.post(
            f"/clothes/{item.id}/variants/{variant.id}/stock/restock/",
            data=json.dumps({"quantity": 20, "reason": "restock"}),
            content_type="application/json",
        )
        self.assertEqual(res.status_code, 200)
        variant.refresh_from_db()
        self.assertEqual(variant.stock, 25)

    def test_reduce_variant_stock(self):
        item = ClothingItem.objects.create(name="Test", price="50.00", material="cotton")
        variant = ClothingVariant.objects.create(
            clothing_item=item, size="M", color="blue", stock=20, sku="T-M-BL"
        )

        res = self.client.patch(
            f"/clothes/{item.id}/variants/{variant.id}/stock/reduce/",
            data=json.dumps({"reduce_stock": 5, "reason": "order"}),
            content_type="application/json",
        )
        self.assertEqual(res.status_code, 200)
        variant.refresh_from_db()
        self.assertEqual(variant.stock, 15)

    def test_get_variant_stock(self):
        item = ClothingItem.objects.create(name="Test", price="50.00", material="cotton")
        variant = ClothingVariant.objects.create(
            clothing_item=item, size="L", color="gray", stock=8, sku="T-L-GR"
        )

        res = self.client.get(f"/clothes/{item.id}/variants/{variant.id}/stock/")
        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertEqual(data["stock"], 8)

    def test_get_stock_logs(self):
        item = ClothingItem.objects.create(name="Test", price="50.00", material="cotton")
        variant = ClothingVariant.objects.create(
            clothing_item=item, size="S", color="yellow", stock=10, sku="T-S-YL"
        )
        StockLog.objects.create(variant=variant, delta=10, reason="restock")
        StockLog.objects.create(variant=variant, delta=-3, reason="order")

        res = self.client.get(f"/clothes/{item.id}/variants/{variant.id}/stock/logs/")
        self.assertEqual(res.status_code, 200)
        self.assertEqual(len(res.json()), 2)

    def test_filter_items_by_category(self):
        cat = ClothingCategory.objects.create(name="Hoodies", slug="hoodies")
        ClothingItem.objects.create(name="Hoodie 1", price="100.00", category=cat)
        ClothingItem.objects.create(name="Hoodie 2", price="150.00", category=cat)
        ClothingItem.objects.create(name="T-Shirt", price="50.00")

        res = self.client.get("/clothes/?category=hoodies")
        self.assertEqual(res.status_code, 200)
        self.assertEqual(len(res.json()), 2)

    def test_filter_items_by_availability(self):
        ClothingItem.objects.create(name="Available", price="50.00", is_available=True)
        ClothingItem.objects.create(name="Unavailable", price="50.00", is_available=False)

        res = self.client.get("/clothes/?is_available=true")
        self.assertEqual(res.status_code, 200)
        self.assertEqual(len(res.json()), 1)

    def test_item_not_found(self):
        res = self.client.get("/clothes/9999/")
        self.assertEqual(res.status_code, 404)

    def test_variant_not_found(self):
        res = self.client.get("/clothes/1/variants/9999/")
        self.assertEqual(res.status_code, 404)
