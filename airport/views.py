from rest_framework import viewsets
from django.db.models.deletion import ProtectedError
from rest_framework import status
from rest_framework.response import Response

from airport.models import Airport
from airport.serializers import AirportSerializer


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


class AirportViewSet(ProtectedDeleteMixin, viewsets.ModelViewSet):
    serializer_class = AirportSerializer
    queryset = Airport.objects.all()


