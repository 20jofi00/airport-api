from django_filters import rest_framework as filters

from airport.models import Airport, Flight


class FlightFilter(filters.FilterSet):
    source = filters.ModelChoiceFilter(
        field_name="route__source",
        queryset=Airport.objects.all(),
    )
    destination = filters.ModelChoiceFilter(
        field_name="route__destination",
        queryset=Airport.objects.all(),
    )
    departure_date = filters.DateFilter(
        field_name="departure_time",
        lookup_expr="date",
        input_formats=["%Y-%m-%d"],
    )

    class Meta:
        model = Flight
        fields = ("source", "destination", "departure_date")
