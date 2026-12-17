from django.contrib.auth import get_user_model
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

User = get_user_model()


class UserTests(APITestCase):
    def setUp(self):
        self.register_url = reverse("user:create")
        self.profile_url = reverse("user:manage")
        self.user = User.objects.create_user(
            email="user@example.com",
            password="Old-pass-4827!",
        )

    def test_register_user(self):
        response = self.client.post(
            self.register_url,
            {
                "email": "new@example.com",
                "password": "New-pass-6392!",
                "is_staff": True,
            },
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)

        user = User.objects.get(email="new@example.com")
        self.assertTrue(user.check_password("New-pass-6392!"))
        self.assertFalse(user.is_staff)
        self.assertNotIn("password", response.data)

    def test_reject_duplicate_email(self):
        response = self.client.post(
            self.register_url,
            {
                "email": self.user.email,
                "password": "New-pass-6392!",
            },
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("email", response.data)
        self.assertEqual(User.objects.count(), 1)

    def test_reject_weak_password(self):
        response = self.client.post(
            self.register_url,
            {
                "email": "new@example.com",
                "password": "123",
            },
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("password", response.data)
        self.assertFalse(User.objects.filter(email="new@example.com").exists())

    def test_use_access_token_to_get_profile(self):
        response = self.client.post(
            reverse("user:token_obtain_pair"),
            {
                "email": self.user.email,
                "password": "Old-pass-4827!",
            },
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn("access", response.data)
        self.assertIn("refresh", response.data)

        self.client.credentials(
            HTTP_AUTHORIZATION="Bearer " + response.data["access"]
        )
        response = self.client.get(self.profile_url)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["id"], self.user.id)
        self.assertEqual(response.data["email"], self.user.email)
        self.assertNotIn("password", response.data)

    def test_guest_cannot_get_profile(self):
        response = self.client.get(self.profile_url)

        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_update_email_without_staff_access(self):
        self.client.force_authenticate(self.user)

        response = self.client.patch(
            self.profile_url,
            {
                "email": "changed@example.com",
                "is_staff": True,
            },
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)

        self.user.refresh_from_db()
        self.assertEqual(self.user.email, "changed@example.com")
        self.assertFalse(self.user.is_staff)

    def test_update_password(self):
        self.client.force_authenticate(self.user)

        response = self.client.patch(
            self.profile_url,
            {"password": "Changed-pass-7159!"},
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)

        self.user.refresh_from_db()
        self.assertTrue(self.user.check_password("Changed-pass-7159!"))
        self.assertFalse(self.user.check_password("Old-pass-4827!"))
        self.assertNotIn("password", response.data)
