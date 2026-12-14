from django_filters import rest_framework as filters

from airport.models import Airport, Flight


class FlightFilter(filters.FilterSet):
    source = filters.ModelChoiceFilter(
        field_name="route__source",
        queryset=Airport.objects.all(),
    )

    class Meta:
        model = Flight
        fields = ("source",)
