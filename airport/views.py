from rest_framework import mixins, viewsets
from django.db.models import Count, F
from rest_framework.permissions import IsAuthenticated
from django.db.models.deletion import ProtectedError
from rest_framework import status
from rest_framework.response import Response
from django_filters.rest_framework import DjangoFilterBackend
from drf_spectacular.utils import extend_schema

from airport.filters import FlightFilter

from airport.models import (
    Airport,
    AirplaneType,
    Airplane,
    Crew,
    Route,
    Flight,
    Order,
)
from airport.serializers import (
    AirportSerializer,
    AirplaneTypeSerializer,
    AirplaneSerializer,
    CrewSerializer,
    RouteSerializer,
    RouteListSerializer,
    RouteDetailSerializer,
    FlightSerializer,
    FlightListSerializer,
    FlightDetailSerializer,
    OrderSerializer,
)


class ProtectedDeleteMixin:
    def destroy(self, request, *args, **kwargs):
        try:
            return super().destroy(request, *args, **kwargs)
        except ProtectedError:
            return Response(
                {
                    "detail": (
                        "Cannot delete this object because "
                        "other records reference it."
                    )
                },
                status=status.HTTP_409_CONFLICT,
            )


@extend_schema(tags=["Airports"])
class AirportViewSet(ProtectedDeleteMixin, viewsets.ModelViewSet):
    serializer_class = AirportSerializer
    queryset = Airport.objects.order_by("id")


@extend_schema(tags=["Airplane types"])
class AirplaneTypeViewSet(ProtectedDeleteMixin, viewsets.ModelViewSet):
    serializer_class = AirplaneTypeSerializer
    queryset = AirplaneType.objects.order_by("id")


@extend_schema(tags=["Airplanes"])
class AirplaneViewSet(ProtectedDeleteMixin, viewsets.ModelViewSet):
    serializer_class = AirplaneSerializer
    queryset = Airplane.objects.order_by("id")


@extend_schema(tags=["Crew"])
class CrewViewSet(viewsets.ModelViewSet):
    serializer_class = CrewSerializer
    queryset = Crew.objects.order_by("id")


@extend_schema(tags=["Routes"])
class RouteViewSet(ProtectedDeleteMixin, viewsets.ModelViewSet):
    serializer_class = RouteSerializer
    queryset = Route.objects.select_related("source", "destination").order_by(
        "id"
    )

    def get_serializer_class(self):
        if self.action == "retrieve":
            return RouteDetailSerializer
        if self.action == "list":
            return RouteListSerializer
        return RouteSerializer


@extend_schema(tags=["Flights"])
class FlightViewSet(
    mixins.ListModelMixin,
    mixins.RetrieveModelMixin,
    mixins.CreateModelMixin,
    mixins.UpdateModelMixin,
    viewsets.GenericViewSet,
):
    """
    View flights and available seats.

    Creating and updating flights requires staff access.
    After tickets are booked, the route, airplane and flight
    times cannot be changed. Flight deletion is not supported.
    """

    serializer_class = FlightSerializer
    queryset = Flight.objects.select_related(
        "route__source",
        "route__destination",
        "airplane",
    ).prefetch_related("crew")
    filter_backends = (DjangoFilterBackend,)
    filterset_class = FlightFilter

    def get_serializer_class(self):
        if self.action == "retrieve":
            return FlightDetailSerializer
        if self.action == "list":
            return FlightListSerializer
        return FlightSerializer

    def get_queryset(self):
        queryset = super().get_queryset()

        if self.action == "list":
            queryset = queryset.annotate(
                tickets_available=(
                    F("airplane__rows") * F("airplane__seats_in_row")
                    - Count("tickets")
                )
            )

        if self.action == "retrieve":
            queryset = queryset.prefetch_related("tickets")

        return queryset.order_by("departure_time", "id")


@extend_schema(tags=["Orders"])
class OrderViewSet(
    mixins.ListModelMixin,
    mixins.RetrieveModelMixin,
    mixins.CreateModelMixin,
    mixins.DestroyModelMixin,
    viewsets.GenericViewSet,
):
    """
    View, create and cancel your own orders.

    Cancelling an order deletes its tickets and releases the seats.
    Orders belonging to other users are not accessible.
    """

    serializer_class = OrderSerializer
    queryset = Order.objects.prefetch_related("tickets")
    permission_classes = (IsAuthenticated,)

    def get_queryset(self):
        queryset = super().get_queryset()
        return queryset.filter(
            user=self.request.user,
        )

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)
