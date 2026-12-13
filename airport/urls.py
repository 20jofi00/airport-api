from rest_framework.routers import DefaultRouter

from airport.views import AirportViewSet

app_name = "airport"

router = DefaultRouter()
router.register("airports", AirportViewSet)

urlpatterns = router.urls
