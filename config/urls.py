from django.contrib import admin
from django.urls import include, path
from drf_spectacular.views import SpectacularAPIView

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
    path(
        "api/schema/",
        SpectacularAPIView.as_view(),
        name="schema",
    ),
]
