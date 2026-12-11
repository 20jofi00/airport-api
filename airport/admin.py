from django.contrib import admin

from airport.models import (
    Airport,
    Airplane,
    AirplaneType,
)

admin.site.register(Airport)
admin.site.register(Airplane)
admin.site.register(AirplaneType)
