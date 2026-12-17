from django_filters import rest_framework as filters

from airport.models import Airport, Flight


class FlightFilter(filters.FilterSet):
    source = filters.ModelChoiceFilter(
        field_name="route__source",
        queryset=Airport.objects.all(),
        help_text="Departure airport ID.",
    )
    destination = filters.ModelChoiceFilter(
        field_name="route__destination",
        queryset=Airport.objects.all(),
        help_text="Arrival airport ID.",
    )
    departure_date = filters.DateFilter(
        field_name="departure_time",
        lookup_expr="date",
        input_formats=["%Y-%m-%d"],
        help_text="Departure date in UTC. Format: YYYY-MM-DD.",
    )

    class Meta:
        model = Flight
        fields = ("source", "destination", "departure_date")
