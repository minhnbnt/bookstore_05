import json

from django.test import TestCase
from django.utils import timezone
from datetime import timedelta

from .models import Manager, ManagerSession


class ManagerServiceTests(TestCase):
    def test_create_manager(self):
        payload = {
            "name": "John Manager",
            "email": "john@manager.com",
            "password": "password123",
            "is_superadmin": False,
        }
        res = self.client.post(
            "/managers/",
            data=json.dumps(payload),
            content_type="application/json",
        )
        self.assertEqual(res.status_code, 201)
        data = res.json()
        self.assertEqual(data["name"], "John Manager")
        self.assertTrue(Manager.objects.filter(email="john@manager.com").exists())

    def test_list_managers(self):
        Manager.objects.create(name="Manager 1", email="m1@test.com")
        Manager.objects.create(name="Manager 2", email="m2@test.com", is_superadmin=True)

        res = self.client.get("/managers/")
        self.assertEqual(res.status_code, 200)
        self.assertEqual(len(res.json()), 2)

    def test_get_manager_detail(self):
        manager = Manager.objects.create(name="Test Manager", email="test@test.com")

        res = self.client.get(f"/managers/{manager.id}/")
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.json()["name"], "Test Manager")

    def test_update_manager(self):
        manager = Manager.objects.create(name="Old Name", email="old@test.com")

        res = self.client.put(
            f"/managers/{manager.id}/",
            data=json.dumps({"name": "New Name", "is_superadmin": True}),
            content_type="application/json",
        )
        self.assertEqual(res.status_code, 200)
        manager.refresh_from_db()
        self.assertEqual(manager.name, "New Name")

    def test_delete_manager(self):
        manager = Manager.objects.create(name="To Delete", email="delete@test.com")

        res = self.client.delete(f"/managers/{manager.id}/")
        self.assertEqual(res.status_code, 204)
        self.assertFalse(Manager.objects.filter(pk=manager.id).exists())

    def test_manager_login_success(self):
        manager = Manager.objects.create(name="Test", email="login@test.com")
        manager.set_password("password123")
        manager.save()

        res = self.client.post(
            "/managers/login/",
            data=json.dumps({"email": "login@test.com", "password": "password123"}),
            content_type="application/json",
        )
        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertIn("token", data)
        self.assertEqual(data["manager"]["name"], "Test")

    def test_manager_login_wrong_password(self):
        manager = Manager.objects.create(name="Test", email="login@test.com")
        manager.set_password("password123")
        manager.save()

        res = self.client.post(
            "/managers/login/",
            data=json.dumps({"email": "login@test.com", "password": "wrongpass"}),
            content_type="application/json",
        )
        self.assertEqual(res.status_code, 401)

    def test_manager_login_nonexistent(self):
        res = self.client.post(
            "/managers/login/",
            data=json.dumps({"email": "notexist@test.com", "password": "password123"}),
            content_type="application/json",
        )
        self.assertEqual(res.status_code, 401)

    def test_manager_logout(self):
        manager = Manager.objects.create(name="Test", email="test@test.com")
        session = ManagerSession.create_for_manager(manager)

        res = self.client.post(
            "/managers/logout/",
            headers={"X-Manager-Token": session.token},
        )
        self.assertEqual(res.status_code, 200)

    def test_manager_verify_valid_token(self):
        manager = Manager.objects.create(name="Test", email="test@test.com")
        session = ManagerSession.create_for_manager(manager)

        res = self.client.get(
            "/managers/verify/",
            headers={"X-Manager-Token": session.token},
        )
        self.assertEqual(res.status_code, 200)
        self.assertTrue(res.json()["valid"])

    def test_manager_verify_expired_token(self):
        manager = Manager.objects.create(name="Test", email="test@test.com")
        session = ManagerSession.objects.create(
            manager=manager,
            token="expired_token",
            expires_at=timezone.now() - timedelta(hours=1),
        )

        res = self.client.get(
            "/managers/verify/",
            headers={"X-Manager-Token": session.token},
        )
        self.assertEqual(res.status_code, 401)
        self.assertFalse(res.json()["valid"])

    def test_manager_verify_invalid_token(self):
        res = self.client.get(
            "/managers/verify/",
            headers={"X-Manager-Token": "invalid_token"},
        )
        self.assertEqual(res.status_code, 401)

    def test_manager_not_found(self):
        res = self.client.get("/managers/9999/")
        self.assertEqual(res.status_code, 404)
