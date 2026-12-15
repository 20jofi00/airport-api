from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase



class UserTests(APITestCase):
    def setUp(self):
        self.profile_url = reverse("user:manage")

    def test_guest_cannot_get_profile(self):
        response = self.client.get(self.profile_url)

        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)
