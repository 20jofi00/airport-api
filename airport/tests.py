
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase




class AirportTests(APITestCase):
    def setUp(self):
        self.flights_url = reverse("airport:flight-list")

    def test_guest_cannot_list_flights(self):
        self.client.force_authenticate(user=None)
        response = self.client.get(self.flights_url)

        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)
