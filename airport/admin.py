from django.contrib import admin

from airport.models import (
    Airport,
    Airplane,
    AirplaneType,
    Crew,
)

admin.site.register(Airport)
admin.site.register(Airplane)
admin.site.register(AirplaneType)
admin.site.register(Crew)
