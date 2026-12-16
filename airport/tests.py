
from django.contrib.auth import get_user_model
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from airport.models import Airport

User = get_user_model()


class AirportTests(APITestCase):
    def setUp(self):
        self.user = User.objects.create_user(email="user@example.com")
        self.client.force_authenticate(self.user)

        self.flights_url = reverse("airport:flight-list")

    def test_guest_cannot_list_flights(self):
        self.client.force_authenticate(user=None)
        response = self.client.get(self.flights_url)

        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_user_cannot_create_airport(self):
        response = self.client.post(
            reverse("airport:airport-list"),
            {
                "name": "Berlin Brandenburg",
                "city": "Berlin",
                "country": "Germany",
                "iata_code": "BER",
            },
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
        self.assertFalse(Airport.objects.filter(iata_code="BER").exists())

    def test_staff_can_create_airport(self):
        self.user.is_staff = True
        self.user.save()

        response = self.client.post(
            reverse("airport:airport-list"),
            {
                "name": "Berlin Brandenburg",
                "city": "Berlin",
                "country": "Germany",
                "iata_code": "BER",
            },
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertTrue(Airport.objects.filter(iata_code="BER").exists())
