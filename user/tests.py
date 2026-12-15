from django.contrib.auth import get_user_model
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

User = get_user_model()


class UserTests(APITestCase):
    def setUp(self):
        self.register_url = reverse("user:create")
        self.profile_url = reverse("user:manage")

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

    def test_guest_cannot_get_profile(self):
        response = self.client.get(self.profile_url)

        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)
