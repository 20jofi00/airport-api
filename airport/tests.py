from datetime import timedelta

from django.contrib.auth import get_user_model
from django.urls import reverse
from django.utils import timezone
from django.forms import modelform_factory
from rest_framework import status
from rest_framework.test import APITestCase

from airport.models import (
    Airplane,
    AirplaneType,
    Airport,
    Crew,
    Flight,
    Order,
    Route,
    Ticket,
)

User = get_user_model()


class AirportTests(APITestCase):
    def setUp(self):
        self.user = User.objects.create_user(email="user@example.com")
        self.client.force_authenticate(self.user)

        self.flights_url = reverse("airport:flight-list")
        self.orders_url = reverse("airport:order-list")

        self.source = Airport.objects.create(
            name="Boryspil",
            city="Kyiv",
            country="Ukraine",
            iata_code="KBP",
        )
        self.destination = Airport.objects.create(
            name="Chopin",
            city="Warsaw",
            country="Poland",
            iata_code="WAW",
        )
        airplane_type = AirplaneType.objects.create(name="Passenger")
        self.airplane = Airplane.objects.create(
            name="Boeing 737",
            registration_number="UR-TEST",
            rows=5,
            seats_in_row=4,
            airplane_type=airplane_type,
        )
        route = Route.objects.create(
            source=self.source,
            destination=self.destination,
            distance=700,
        )
        return_route = Route.objects.create(
            source=self.destination,
            destination=self.source,
            distance=700,
        )

        departure = timezone.now() + timedelta(days=1)

        self.flight = Flight.objects.create(
            route=route,
            airplane=self.airplane,
            departure_time=departure,
            arrival_time=departure + timedelta(hours=2),
            price=1000,
        )
        self.return_flight = Flight.objects.create(
            route=return_route,
            airplane=self.airplane,
            departure_time=departure + timedelta(days=1),
            arrival_time=departure + timedelta(days=1, hours=2),
            price=1200,
        )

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

    def test_staff_cannot_delete_flight(self):
        self.user.is_staff = True
        self.user.save()

        response = self.client.delete(
            reverse("airport:flight-detail", args=[self.flight.id])
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_405_METHOD_NOT_ALLOWED,
        )
        self.assertTrue(Flight.objects.filter(id=self.flight.id).exists())

    def test_reject_arrival_before_departure(self):
        self.user.is_staff = True
        self.user.save()
        departure = timezone.now() + timedelta(days=3)

        response = self.client.post(
            self.flights_url,
            {
                "route": self.flight.route_id,
                "airplane": self.airplane.id,
                "departure_time": departure.isoformat(),
                "arrival_time": (departure - timedelta(hours=1)).isoformat(),
                "price": 1000,
            },
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("arrival_time", response.data)
        self.assertEqual(Flight.objects.count(), 2)

    def test_reject_overlapping_flight(self):
        self.user.is_staff = True
        self.user.save()

        response = self.client.post(
            self.flights_url,
            {
                "route": self.flight.route_id,
                "airplane": self.airplane.id,
                "departure_time": (
                    self.flight.departure_time + timedelta(minutes=30)
                ).isoformat(),
                "arrival_time": (
                    self.flight.arrival_time + timedelta(hours=1)
                ).isoformat(),
                "price": 1000,
            },
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("airplane", response.data)
        self.assertEqual(Flight.objects.count(), 2)

    def test_filter_flights_by_source(self):
        response = self.client.get(
            self.flights_url,
            {"source": self.source.id},
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["count"], 1)
        self.assertEqual(
            response.data["results"][0]["id"],
            self.flight.id,
        )

    def test_filter_flights_by_destination(self):
        response = self.client.get(
            self.flights_url,
            {"destination": self.source.id},
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["count"], 1)
        self.assertEqual(
            response.data["results"][0]["id"],
            self.return_flight.id,
        )

    def test_filter_flights_by_date(self):
        response = self.client.get(
            self.flights_url,
            {
                "departure_date": (
                    self.flight.departure_time.date().isoformat()
                )
            },
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["count"], 1)
        self.assertEqual(
            response.data["results"][0]["id"],
            self.flight.id,
        )

    def test_crew_pagination(self):
        for number in range(12):
            Crew.objects.create(
                first_name=f"Person {number}",
                last_name="Test",
            )

        response = self.client.get(reverse("airport:crew-list"))

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["count"], 12)
        self.assertEqual(len(response.data["results"]), 10)
        self.assertIsNotNone(response.data["next"])

        response = self.client.get(
            reverse("airport:crew-list"),
            {"page": 2},
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data["results"]), 2)
        self.assertIsNone(response.data["next"])

    def test_create_order(self):
        other_user = User.objects.create_user(email="other@example.com")

        response = self.client.post(
            self.orders_url,
            {
                "user": other_user.id,
                "tickets": [
                    {
                        "flight": self.flight.id,
                        "row": 1,
                        "seat": 1,
                        "price": 1,
                    }
                ],
            },
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)

        order = Order.objects.get(id=response.data["id"])
        self.assertEqual(order.user, self.user)

        ticket = order.tickets.get()
        self.assertEqual(ticket.flight, self.flight)
        self.assertEqual(ticket.row, 1)
        self.assertEqual(ticket.seat, 1)
        self.assertEqual(ticket.price, self.flight.price)

    def test_list_only_own_orders(self):
        own_order = Order.objects.create(user=self.user)
        other_user = User.objects.create_user(email="other@example.com")
        Order.objects.create(user=other_user)

        response = self.client.get(self.orders_url)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["count"], 1)
        self.assertEqual(
            response.data["results"][0]["id"],
            own_order.id,
        )

    def test_cannot_access_another_users_order(self):
        other_user = User.objects.create_user(email="other@example.com")
        order = Order.objects.create(user=other_user)
        url = reverse("airport:order-detail", args=[order.id])

        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

        response = self.client.delete(url)
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)
        self.assertTrue(Order.objects.filter(id=order.id).exists())

    def test_cancel_order(self):
        order = Order.objects.create(user=self.user)
        ticket = Ticket.objects.create(
            order=order,
            flight=self.flight,
            row=1,
            seat=1,
            price=self.flight.price,
        )

        response = self.client.delete(
            reverse("airport:order-detail", args=[order.id])
        )

        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)
        self.assertFalse(Order.objects.filter(id=order.id).exists())
        self.assertFalse(Ticket.objects.filter(id=ticket.id).exists())

    def test_reject_booked_seat(self):
        order = Order.objects.create(user=self.user)
        Ticket.objects.create(
            order=order,
            flight=self.flight,
            row=1,
            seat=1,
            price=self.flight.price,
        )

        response = self.client.post(
            self.orders_url,
            {"tickets": [{"flight": self.flight.id, "row": 1, "seat": 1}]},
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(Order.objects.count(), 1)
        self.assertEqual(Ticket.objects.count(), 1)

    def test_reject_duplicate_seats_in_order(self):
        response = self.client.post(
            self.orders_url,
            {
                "tickets": [
                    {"flight": self.flight.id, "row": 1, "seat": 1},
                    {"flight": self.flight.id, "row": 1, "seat": 1},
                ]
            },
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("tickets", response.data)
        self.assertEqual(Order.objects.count(), 0)
        self.assertEqual(Ticket.objects.count(), 0)

    def test_reject_seat_outside_airplane(self):
        response = self.client.post(
            self.orders_url,
            {
                "tickets": [
                    {
                        "flight": self.flight.id,
                        "row": self.airplane.rows + 1,
                        "seat": self.airplane.seats_in_row + 1,
                    }
                ]
            },
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("row", response.data["tickets"][0])
        self.assertIn("seat", response.data["tickets"][0])
        self.assertEqual(Order.objects.count(), 0)

    def test_reject_ticket_for_departed_flight(self):
        self.flight.departure_time = timezone.now() - timedelta(hours=2)
        self.flight.arrival_time = timezone.now() - timedelta(hours=1)
        self.flight.save()

        response = self.client.post(
            self.orders_url,
            {"tickets": [{"flight": self.flight.id, "row": 1, "seat": 1}]},
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("flight", response.data["tickets"][0])
        self.assertEqual(Order.objects.count(), 0)

    def test_admin_rejects_overlapping_flight(self):
        form_class = modelform_factory(Flight, fields="__all__")
        form = form_class(
            data={
                "route": self.flight.route_id,
                "airplane": self.airplane.pk,
                "departure_time": self.flight.departure_time,
                "arrival_time": self.flight.arrival_time,
                "price": 1000,
            }
        )

        self.assertFalse(form.is_valid())
        self.assertIn("airplane", form.errors)
