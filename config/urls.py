from django.contrib import admin
from django.urls import include, path

urlpatterns = [
    path("admin/", admin.site.urls),
    path(
        "api/user/",
        include("user.urls"),
        name="user",
    ),
    path(
        "api/airport/",
        include("airport.urls"),
        name="airport",
    ),
]
