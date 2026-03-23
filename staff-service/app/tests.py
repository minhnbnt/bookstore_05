import json

from django.test import TestCase
from django.utils import timezone
from datetime import timedelta

from .models import Staff, StaffSession


class StaffServiceTests(TestCase):
    def test_create_staff(self):
        payload = {
            "name": "John Staff",
            "email": "john@staff.com",
            "password": "password123",
            "role": "support",
        }
        res = self.client.post(
            "/staff/",
            data=json.dumps(payload),
            content_type="application/json",
        )
        self.assertEqual(res.status_code, 201)
        data = res.json()
        self.assertEqual(data["name"], "John Staff")
        self.assertTrue(Staff.objects.filter(email="john@staff.com").exists())

    def test_list_staff(self):
        Staff.objects.create(name="Staff 1", email="s1@test.com", role="support")
        Staff.objects.create(name="Staff 2", email="s2@test.com", role="shipper")

        res = self.client.get("/staff/")
        self.assertEqual(res.status_code, 200)
        self.assertEqual(len(res.json()), 2)

    def test_get_staff_detail(self):
        staff = Staff.objects.create(name="Test Staff", email="test@test.com")

        res = self.client.get(f"/staff/{staff.id}/")
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.json()["name"], "Test Staff")

    def test_update_staff(self):
        staff = Staff.objects.create(name="Old Name", email="old@test.com", role="support")

        res = self.client.put(
            f"/staff/{staff.id}/",
            data=json.dumps({"name": "New Name", "role": "shipper"}),
            content_type="application/json",
        )
        self.assertEqual(res.status_code, 200)
        staff.refresh_from_db()
        self.assertEqual(staff.name, "New Name")

    def test_delete_staff(self):
        staff = Staff.objects.create(name="To Delete", email="delete@test.com")

        res = self.client.delete(f"/staff/{staff.id}/")
        self.assertEqual(res.status_code, 204)
        self.assertFalse(Staff.objects.filter(pk=staff.id).exists())

    def test_staff_login_success(self):
        staff = Staff.objects.create(name="Test", email="login@test.com")
        staff.set_password("password123")
        staff.save()

        res = self.client.post(
            "/staff/login/",
            data=json.dumps({"email": "login@test.com", "password": "password123"}),
            content_type="application/json",
        )
        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertIn("token", data)
        self.assertEqual(data["staff"]["name"], "Test")

    def test_staff_login_wrong_password(self):
        staff = Staff.objects.create(name="Test", email="login@test.com")
        staff.set_password("password123")
        staff.save()

        res = self.client.post(
            "/staff/login/",
            data=json.dumps({"email": "login@test.com", "password": "wrongpass"}),
            content_type="application/json",
        )
        self.assertEqual(res.status_code, 401)

    def test_staff_login_inactive_account(self):
        staff = Staff.objects.create(name="Test", email="login@test.com", is_active=False)
        staff.set_password("password123")
        staff.save()

        res = self.client.post(
            "/staff/login/",
            data=json.dumps({"email": "login@test.com", "password": "password123"}),
            content_type="application/json",
        )
        self.assertEqual(res.status_code, 403)

    def test_staff_login_nonexistent(self):
        res = self.client.post(
            "/staff/login/",
            data=json.dumps({"email": "notexist@test.com", "password": "password123"}),
            content_type="application/json",
        )
        self.assertEqual(res.status_code, 401)

    def test_staff_logout(self):
        staff = Staff.objects.create(name="Test", email="test@test.com")
        session = StaffSession.create_for_staff(staff)

        res = self.client.post(
            "/staff/logout/",
            headers={"X-Staff-Token": session.token},
        )
        self.assertEqual(res.status_code, 200)

    def test_staff_verify_valid_token(self):
        staff = Staff.objects.create(name="Test", email="test@test.com")
        session = StaffSession.create_for_staff(staff)

        res = self.client.get(
            "/staff/verify/",
            headers={"X-Staff-Token": session.token},
        )
        self.assertEqual(res.status_code, 200)
        self.assertTrue(res.json()["valid"])

    def test_staff_verify_expired_token(self):
        staff = Staff.objects.create(name="Test", email="test@test.com")
        session = StaffSession.objects.create(
            staff=staff,
            token="expired_token",
            expires_at=timezone.now() - timedelta(hours=1),
        )

        res = self.client.get(
            "/staff/verify/",
            headers={"X-Staff-Token": session.token},
        )
        self.assertEqual(res.status_code, 401)
        self.assertFalse(res.json()["valid"])

    def test_staff_verify_invalid_token(self):
        res = self.client.get(
            "/staff/verify/",
            headers={"X-Staff-Token": "invalid_token"},
        )
        self.assertEqual(res.status_code, 401)

    def test_patch_staff_active_status(self):
        staff = Staff.objects.create(name="Test", email="test@test.com", is_active=True)

        res = self.client.patch(
            f"/staff/{staff.id}/",
            data=json.dumps({"is_active": False}),
            content_type="application/json",
        )
        self.assertEqual(res.status_code, 200)
        staff.refresh_from_db()
        self.assertFalse(staff.is_active)

    def test_staff_not_found(self):
        res = self.client.get("/staff/9999/")
        self.assertEqual(res.status_code, 404)
