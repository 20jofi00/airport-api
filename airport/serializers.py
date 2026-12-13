from django.db import IntegrityError
from rest_framework import serializers
from django.core.exceptions import ValidationError as DjangoValidationError
from django.utils import timezone

from airport.locking import locked_airport_write

from airport.models import (
    Airport,
    Airplane,
    AirplaneType,
    Crew,
    Route,
    Flight,
    Order,
    Ticket,
)


class AirportSerializer(serializers.ModelSerializer):
    class Meta:
        model = Airport
        fields = ("id", "name", "city", "country", "iata_code")


class AirplaneTypeSerializer(serializers.ModelSerializer):
    class Meta:
        model = AirplaneType
        fields = ("id", "name")


class LockedWriteSerializerMixin:
    def _fresh_values(self, values, locked):
        values = dict(values)
        if self.Meta.model is Flight:
            for field, collection in (
                ("route", "routes"),
                ("airplane", "airplanes"),
            ):
                if field in values:
                    obj = locked[collection].get(values[field].pk)
                    if obj is None:
                        raise serializers.ValidationError(
                            {field: "The selected object no longer exists."}
                        )
                    values[field] = obj
        return values

    def create(self, validated_data):
        with locked_airport_write(
            self.Meta.model, values=validated_data
        ) as locked:
            values = self._fresh_values(validated_data, locked)
            return super().create(self.validate(values))

    def update(self, instance, validated_data):
        with locked_airport_write(
            self.Meta.model,
            pk=instance.pk,
            values=validated_data,
        ) as locked:
            fresh = locked["instance"]
            if fresh is None:
                raise serializers.ValidationError(
                    "The object no longer exists."
                )
            self.instance = fresh
            values = self._fresh_values(validated_data, locked)
            return super().update(fresh, self.validate(values))


class AirplaneSerializer(
    LockedWriteSerializerMixin, serializers.ModelSerializer
):
    class Meta:
        model = Airplane
        fields = (
            "id",
            "name",
            "registration_number",
            "rows",
            "seats_in_row",
            "airplane_type",
            "capacity",
        )
        read_only_fields = ("id", "capacity")

    def validate(self, attrs):
        airplane = self.instance

        if airplane is None:
            return attrs

        rows = attrs.get("rows", airplane.rows)
        seats_in_row = attrs.get("seats_in_row", airplane.seats_in_row)

        changed = (
            rows != airplane.rows or seats_in_row != airplane.seats_in_row
        )

        if (
            changed
            and Ticket.objects.filter(
                flight__airplane=airplane,
            ).exists()
        ):
            raise serializers.ValidationError(
                "Cannot change the seating layout of an airplane "
                "with booked tickets."
            )

        return attrs


class CrewSerializer(serializers.ModelSerializer):
    class Meta:
        model = Crew
        fields = (
            "id",
            "first_name",
            "last_name",
        )


class RouteSerializer(LockedWriteSerializerMixin, serializers.ModelSerializer):
    class Meta:
        model = Route
        fields = (
            "id",
            "source",
            "destination",
            "distance",
        )

    def validate(self, attrs):
        if self.instance is not None:
            changed = any(
                field in attrs
                and attrs[field] != getattr(self.instance, field)
                for field in ("source", "destination")
            )
            if (
                changed
                and Ticket.objects.filter(
                    flight__route=self.instance,
                ).exists()
            ):
                raise serializers.ValidationError(
                    "Cannot change the direction of a route "
                    "with booked tickets."
                )

        source = attrs.get(
            "source",
            getattr(self.instance, "source", None),
        )
        destination = attrs.get(
            "destination",
            getattr(self.instance, "destination", None),
        )

        if source is not None and source == destination:
            raise serializers.ValidationError(
                {
                    "destination": (
                        "Departure and destination airports must differ."
                    ),
                }
            )
        return attrs


class RouteListSerializer(RouteSerializer):
    source = serializers.SlugRelatedField(
        read_only=True,
        slug_field="iata_code",
    )
    destination = serializers.SlugRelatedField(
        read_only=True,
        slug_field="iata_code",
    )


class RouteDetailSerializer(RouteSerializer):
    source = AirportSerializer(read_only=True)
    destination = AirportSerializer(read_only=True)


class FlightSerializer(
    LockedWriteSerializerMixin, serializers.ModelSerializer
):
    class Meta:
        model = Flight
        fields = (
            "id",
            "route",
            "airplane",
            "crew",
            "departure_time",
            "arrival_time",
            "price",
        )

    def validate(self, attrs):
        flight = self.instance
        protected_fields = (
            "route",
            "airplane",
            "departure_time",
            "arrival_time",
        )

        if flight is not None:
            changed_fields = [
                field
                for field in protected_fields
                if field in attrs and attrs[field] != getattr(flight, field)
            ]

            if changed_fields and flight.tickets.exists():
                raise serializers.ValidationError(
                    {
                        field: "Cannot change this field after tickets are booked"
                        for field in changed_fields
                    }
                )
        departure_time = attrs.get(
            "departure_time",
            getattr(self.instance, "departure_time", None),
        )

        arrival_time = attrs.get(
            "arrival_time",
            getattr(self.instance, "arrival_time", None),
        )
        now = timezone.now()

        departure_changed = (
            self.instance is None
            or departure_time != self.instance.departure_time
        )

        if (
            departure_time is not None
            and departure_changed
            and departure_time <= now
        ):
            raise serializers.ValidationError(
                {"departure_time": "Departure time must be in the future."}
            )

        if (
            departure_time is not None
            and arrival_time is not None
            and departure_time >= arrival_time
        ):
            raise serializers.ValidationError(
                {
                    "arrival_time": (
                        "Arrival time must be later than departure time."
                    ),
                }
            )

        airplane = attrs.get(
            "airplane",
            getattr(self.instance, "airplane", None),
        )

        if (
            airplane is not None
            and departure_time is not None
            and arrival_time is not None
        ):
            overlapping_flights = Flight.objects.filter(
                airplane=airplane,
                departure_time__lt=arrival_time,
                arrival_time__gt=departure_time,
            )

            if self.instance is not None:
                overlapping_flights = overlapping_flights.exclude(
                    pk=self.instance.pk,
                )

            if overlapping_flights.exists():
                raise serializers.ValidationError(
                    {
                        "airplane": (
                            "This airplane already has a flight "
                            "during the selected time."
                        ),
                    }
                )
        return attrs


class FlightListSerializer(FlightSerializer):
    route = RouteListSerializer(read_only=True)
    airplane = serializers.SlugRelatedField(read_only=True, slug_field="name")
    tickets_available = serializers.IntegerField(read_only=True)

    class Meta(FlightSerializer.Meta):
        fields = FlightSerializer.Meta.fields + ("tickets_available",)


class TakenPlaceSerializer(serializers.ModelSerializer):
    class Meta:
        model = Ticket
        fields = ("row", "seat")


class FlightDetailSerializer(FlightSerializer):
    route = RouteDetailSerializer(read_only=True)
    airplane = AirplaneSerializer(read_only=True)
    crew = serializers.StringRelatedField(many=True)
    taken_places = TakenPlaceSerializer(
        source="tickets", many=True, read_only=True
    )

    class Meta(FlightSerializer.Meta):
        fields = FlightSerializer.Meta.fields + ("taken_places",)


class TicketSerializer(serializers.ModelSerializer):
    class Meta:
        model = Ticket
        fields = (
            "id",
            "order",
            "flight",
            "row",
            "seat",
            "price",
        )

        read_only_fields = ("id", "order", "price")

    def validate(self, attrs):
        attrs = super().validate(attrs)

        flight = attrs.get(
            "flight",
            getattr(self.instance, "flight", None),
        )
        row = attrs.get("row", getattr(self.instance, "row", None))
        seat = attrs.get("seat", getattr(self.instance, "seat", None))

        if flight is not None and row is not None and seat is not None:
            try:
                Ticket.validate_seat(
                    row=row,
                    seat=seat,
                    airplane=flight.airplane,
                )
            except DjangoValidationError as error:
                raise serializers.ValidationError(
                    error.message_dict
                ) from error

        now = timezone.now()

        if flight is not None and flight.departure_time <= now:
            raise serializers.ValidationError(
                {"flight": "This flight has already departed."}
            )
        taken = Ticket.objects.filter(
            flight=flight,
            row=row,
            seat=seat,
        )

        if self.instance is not None:
            taken = taken.exclude(pk=self.instance.pk)

        if taken.exists():
            raise serializers.ValidationError(
                {"seat": "This seat is already booked."}
            )

        return attrs


class OrderSerializer(serializers.ModelSerializer):
    tickets = TicketSerializer(many=True, allow_empty=False)

    class Meta:
        model = Order
        fields = (
            "id",
            "user",
            "created_at",
            "tickets",
        )
        read_only_fields = ("id", "user")

    def validate(self, attrs):
        attrs = super().validate(attrs)
        places = set()

        for ticket in attrs["tickets"]:
            place = (
                ticket["flight"].pk,
                ticket["row"],
                ticket["seat"],
            )

            if place in places:
                raise serializers.ValidationError(
                    {"tickets": "The same seat appears more than once."}
                )

            places.add(place)

        return attrs

    def create(self, validated_data):
        tickets_data = validated_data.pop("tickets")
        flight_ids = {ticket["flight"].pk for ticket in tickets_data}

        try:
            with locked_airport_write(Flight, flight_ids=flight_ids) as locked:
                flights = locked["flights"]

                if len(flights) != len(flight_ids):
                    raise serializers.ValidationError(
                        {"tickets": "One of the flights no longer exists."}
                    )

                order = Order.objects.create(**validated_data)

                for ticket_data in tickets_data:
                    flight = flights[ticket_data["flight"].pk]

                    if flight.departure_time <= timezone.now():
                        raise serializers.ValidationError(
                            {
                                "tickets": "One of the flights has already departed."
                            }
                        )

                    try:
                        Ticket.validate_seat(
                            row=ticket_data["row"],
                            seat=ticket_data["seat"],
                            airplane=flight.airplane,
                        )
                    except DjangoValidationError as error:
                        raise serializers.ValidationError(
                            {"tickets": error.message_dict}
                        ) from error

                    Ticket.objects.create(
                        order=order,
                        flight=flight,
                        row=ticket_data["row"],
                        seat=ticket_data["seat"],
                        price=flight.price,
                    )

        except IntegrityError as error:
            cause = error.__cause__
            constraint = getattr(
                getattr(cause, "diag", None),
                "constraint_name",
                None,
            )

            if constraint == "unique_seat_per_flight":
                raise serializers.ValidationError(
                    {"tickets": "One of the selected seats is already booked."}
                ) from error

            raise

        return order
