from django.db import models

from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import MinValueValidator, RegexValidator


class Airport(models.Model):
    name = models.CharField(max_length=55, unique=True)
    city = models.CharField(max_length=55)
    country = models.CharField(max_length=55)
    iata_code = models.CharField(
        max_length=3,
        unique=True,
        validators=[
            RegexValidator(
                regex=r"\A[A-Z]{3}\Z",
                message="IATA code must contain exactly 3 uppercase Latin letters.",
            ),
        ],
    )

    def __str__(self):
        return f"{self.name} ({self.iata_code})"


class AirplaneType(models.Model):
    name = models.CharField(max_length=55, unique=True)

    def __str__(self):
        return self.name


class Airplane(models.Model):
    name = models.CharField(max_length=55)
    registration_number = models.CharField(max_length=20, unique=True)
    rows = models.PositiveIntegerField(validators=[MinValueValidator(1)])
    seats_in_row = models.PositiveIntegerField(
        validators=[MinValueValidator(1)]
    )
    airplane_type = models.ForeignKey(
        AirplaneType,
        related_name="airplanes",
        on_delete=models.PROTECT,
    )

    @property
    def capacity(self) -> int:
        return self.rows * self.seats_in_row

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=(
                    models.Q(rows__gt=0) & models.Q(seats_in_row__gt=0)
                ),
                name="airplane_seat_dimensions_must_be_positive",
            ),
        ]

    def clean(self):
        super().clean()

        if not self.pk:
            return

        old_airplane = Airplane.objects.get(pk=self.pk)
        changed = (
            self.rows != old_airplane.rows
            or self.seats_in_row != old_airplane.seats_in_row
        )

        if changed and Ticket.objects.filter(flight__airplane=self).exists():
            raise ValidationError(
                "Cannot change the seating layout of an airplane "
                "with booked tickets."
            )

    def __str__(self):
        return (
            f"{self.name} - {self.airplane_type}, {self.registration_number}"
        )


class Crew(models.Model):
    first_name = models.CharField(max_length=88)
    last_name = models.CharField(max_length=88)

    def __str__(self):
        return f"{self.first_name} {self.last_name}"


class Route(models.Model):
    source = models.ForeignKey(
        Airport,
        related_name="departing_routes",
        on_delete=models.PROTECT,
    )
    destination = models.ForeignKey(
        Airport,
        related_name="arriving_routes",
        on_delete=models.PROTECT,
    )
    distance = models.PositiveIntegerField(validators=[MinValueValidator(1)])

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=("source", "destination"),
                name="unique_route_direction",
            ),
            models.CheckConstraint(
                condition=~models.Q(source=models.F("destination")),
                name="route_airports_must_differ",
            ),
            models.CheckConstraint(
                condition=models.Q(distance__gt=0),
                name="route_distance_must_be_positive",
            ),
        ]

    def clean(self):
        super().clean()

        if not self.pk:
            return

        old_route = Route.objects.get(pk=self.pk)
        changed = (
            self.source_id != old_route.source_id
            or self.destination_id != old_route.destination_id
        )

        if changed and Ticket.objects.filter(flight__route=self).exists():
            raise ValidationError(
                "Cannot change the direction of a route "
                "with booked tickets."
            )

    def __str__(self):
        return f"{self.source.iata_code} to {self.destination.iata_code}"


class Flight(models.Model):
    route = models.ForeignKey(
        Route,
        related_name="flights",
        on_delete=models.PROTECT,
    )
    airplane = models.ForeignKey(
        Airplane,
        related_name="flights",
        on_delete=models.PROTECT,
    )
    crew = models.ManyToManyField(
        Crew,
        related_name="flights",
        blank=True,
    )
    departure_time = models.DateTimeField()
    arrival_time = models.DateTimeField()
    price = models.PositiveIntegerField(validators=[MinValueValidator(1)])

    class Meta:
        ordering = ("departure_time", "id")
        constraints = [
            models.CheckConstraint(
                condition=models.Q(
                    arrival_time__gt=models.F("departure_time")
                ),
                name="flight_arrival_after_departure",
            ),
        ]

    @staticmethod
    def has_overlap(airplane_id, departure, arrival, pk=None):
        if not all((airplane_id, departure, arrival)):
            return False

        return (
            Flight.objects.filter(
                airplane_id=airplane_id,
                departure_time__lt=arrival,
                arrival_time__gt=departure,
            )
            .exclude(pk=pk)
            .exists()
        )

    def clean(self):
        super().clean()
        if self.has_overlap(
            self.airplane_id,
            self.departure_time,
            self.arrival_time,
            self.pk,
        ):
            raise ValidationError(
                {"airplane": "This airplane already has a flight."}
            )

        if not self.pk:
            return

        old_flight = Flight.objects.get(pk=self.pk)
        changed = (
            self.route_id != old_flight.route_id
            or self.airplane_id != old_flight.airplane_id
            or self.departure_time != old_flight.departure_time
            or self.arrival_time != old_flight.arrival_time
        )

        if changed and self.tickets.exists():
            raise ValidationError(
                "Cannot change the route, airplane or times "
                "of a flight with booked tickets."
            )

    def __str__(self):
        return f"{self.route} — {self.departure_time}"


class Order(models.Model):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        related_name="orders",
        on_delete=models.PROTECT,
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ("-created_at", "id")

    def __str__(self):
        return f"Order {self.pk}"


class Ticket(models.Model):
    order = models.ForeignKey(
        Order,
        related_name="tickets",
        on_delete=models.CASCADE,
    )
    flight = models.ForeignKey(
        Flight,
        related_name="tickets",
        on_delete=models.PROTECT,
    )
    row = models.PositiveIntegerField(validators=[MinValueValidator(1)])
    seat = models.PositiveIntegerField(validators=[MinValueValidator(1)])
    price = models.PositiveIntegerField(validators=[MinValueValidator(1)])

    class Meta:
        ordering = ("flight_id", "row", "seat")
        constraints = [
            models.UniqueConstraint(
                fields=("flight", "row", "seat"),
                name="unique_seat_per_flight",
            ),
            models.CheckConstraint(
                condition=models.Q(row__gt=0) & models.Q(seat__gt=0),
                name="ticket_row_and_seat_must_be_positive",
            ),
        ]

    @staticmethod
    def validate_seat(row, seat, airplane):
        errors = {}

        if not 1 <= row <= airplane.rows:
            errors["row"] = f"Row must be between 1 and {airplane.rows}."

        if not 1 <= seat <= airplane.seats_in_row:
            errors["seat"] = (
                f"Seat must be between 1 and {airplane.seats_in_row}."
            )

        if errors:
            raise ValidationError(errors)

    def clean(self):
        super().clean()

        if self.flight_id and self.row is not None and self.seat is not None:
            self.validate_seat(
                self.row,
                self.seat,
                self.flight.airplane,
            )

    def __str__(self):
        return f"Flight {self.flight_id}: " f"row {self.row}, seat {self.seat}"
