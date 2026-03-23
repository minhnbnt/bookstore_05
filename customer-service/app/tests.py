import json

from django.test import TestCase

from .models import Customer, CustomerAddress, CustomerToken


class CustomerServiceTests(TestCase):
    def test_create_customer(self):
        payload = {
            "name": "John Doe",
            "email": "john@example.com",
            "password": "password123",
        }
        res = self.client.post(
            "/customers/",
            data=json.dumps(payload),
            content_type="application/json",
        )
        self.assertEqual(res.status_code, 201)
        data = res.json()
        self.assertEqual(data["name"], "John Doe")
        self.assertEqual(data["email"], "john@example.com")

    def test_list_customers(self):
        Customer.objects.create(name="Customer 1", email="c1@test.com")
        Customer.objects.create(name="Customer 2", email="c2@test.com")

        res = self.client.get("/customers/")
        self.assertEqual(res.status_code, 200)
        self.assertEqual(len(res.json()), 2)

    def test_get_customer_detail(self):
        customer = Customer.objects.create(
            name="Test Customer", email="test@test.com"
        )

        res = self.client.get(f"/customers/{customer.id}/")
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.json()["name"], "Test Customer")

    def test_update_customer(self):
        customer = Customer.objects.create(
            name="Old Name", email="old@test.com"
        )

        res = self.client.put(
            f"/customers/{customer.id}/",
            data=json.dumps({"name": "New Name", "email": "new@test.com"}),
            content_type="application/json",
        )
        self.assertEqual(res.status_code, 200)
        customer.refresh_from_db()
        self.assertEqual(customer.name, "New Name")

    def test_customer_password_change(self):
        customer = Customer.objects.create(name="Test", email="test@test.com")
        customer.set_password("oldpassword")
        customer.save()

        res = self.client.patch(
            f"/customers/{customer.id}/password/",
            data=json.dumps({"old_password": "oldpassword", "new_password": "newpassword"}),
            content_type="application/json",
        )
        self.assertEqual(res.status_code, 200)
        customer.refresh_from_db()
        self.assertTrue(customer.check_password("newpassword"))

    def test_customer_password_change_wrong_old(self):
        customer = Customer.objects.create(name="Test", email="test@test.com")
        customer.set_password("oldpassword")
        customer.save()

        res = self.client.patch(
            f"/customers/{customer.id}/password/",
            data=json.dumps({"old_password": "wrongpassword", "new_password": "newpassword"}),
            content_type="application/json",
        )
        self.assertEqual(res.status_code, 400)

    def test_create_customer_address(self):
        customer = Customer.objects.create(
            name="Test Customer", email="test@test.com"
        )

        payload = {
            "label": "Home",
            "full_name": "John Doe",
            "phone": "0123456789",
            "street": "123 Main St",
            "district": "District 1",
            "city": "HCMC",
        }
        res = self.client.post(
            f"/customers/{customer.id}/addresses/",
            data=json.dumps(payload),
            content_type="application/json",
        )
        self.assertEqual(res.status_code, 201)
        data = res.json()
        self.assertEqual(data["label"], "Home")

    def test_list_customer_addresses(self):
        customer = Customer.objects.create(
            name="Test Customer", email="test@test.com"
        )
        CustomerAddress.objects.create(
            customer=customer, label="Home", full_name="John",
            phone="0123456789", street="123 Main", district="D1", city="HCMC"
        )
        CustomerAddress.objects.create(
            customer=customer, label="Office", full_name="John",
            phone="0123456789", street="456 Office St", district="D2", city="HCMC"
        )

        res = self.client.get(f"/customers/{customer.id}/addresses/")
        self.assertEqual(res.status_code, 200)
        self.assertEqual(len(res.json()), 2)

    def test_update_customer_address(self):
        customer = Customer.objects.create(
            name="Test Customer", email="test@test.com"
        )
        address = CustomerAddress.objects.create(
            customer=customer, label="Home", full_name="John",
            phone="0123456789", street="123 Main", district="D1", city="HCMC"
        )

        res = self.client.put(
            f"/customers/{customer.id}/addresses/{address.id}/",
            data=json.dumps({
                "label": "Updated Home",
                "customer": customer.id,
                "full_name": "John",
                "phone": "0123456789",
                "street": "123 Main",
                "district": "D1",
                "city": "HCMC"
            }),
            content_type="application/json",
        )
        self.assertEqual(res.status_code, 200)
        address.refresh_from_db()
        self.assertEqual(address.label, "Updated Home")

    def test_delete_customer_address(self):
        customer = Customer.objects.create(
            name="Test Customer", email="test@test.com"
        )
        address = CustomerAddress.objects.create(
            customer=customer, label="Home", full_name="John",
            phone="0123456789", street="123 Main", district="D1", city="HCMC"
        )

        res = self.client.delete(f"/customers/{customer.id}/addresses/{address.id}/")
        self.assertEqual(res.status_code, 204)
        self.assertFalse(CustomerAddress.objects.filter(pk=address.id).exists())

    def test_set_default_address(self):
        customer = Customer.objects.create(
            name="Test Customer", email="test@test.com"
        )
        addr1 = CustomerAddress.objects.create(
            customer=customer, label="Home", full_name="John",
            phone="0123456789", street="123 Main", district="D1", city="HCMC", is_default=False
        )
        addr2 = CustomerAddress.objects.create(
            customer=customer, label="Office", full_name="John",
            phone="0123456789", street="456 Office", district="D2", city="HCMC", is_default=True
        )

        res = self.client.patch(
            f"/customers/{customer.id}/addresses/{addr1.id}/default/",
            data=json.dumps({}),
            content_type="application/json",
        )
        self.assertEqual(res.status_code, 200)
        addr1.refresh_from_db()
        addr2.refresh_from_db()
        self.assertTrue(addr1.is_default)
        self.assertFalse(addr2.is_default)

    def test_customer_not_found(self):
        res = self.client.get("/customers/9999/")
        self.assertEqual(res.status_code, 404)

    def test_create_customer_without_password(self):
        payload = {
            "name": "No Password",
            "email": "nopass@test.com",
        }
        res = self.client.post(
            "/customers/",
            data=json.dumps(payload),
            content_type="application/json",
        )
        self.assertEqual(res.status_code, 400)
