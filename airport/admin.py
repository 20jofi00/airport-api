from django.contrib import admin

from airport.models import (
    Airport,
    AirplaneType,
)

admin.site.register(Airport)
admin.site.register(AirplaneType)
