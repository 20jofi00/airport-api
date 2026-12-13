from rest_framework.routers import DefaultRouter

from airport.views import AirportViewSet, AirplaneTypeViewSet, AirplaneViewSet, CrewViewSet

app_name = "airport"

router = DefaultRouter()
router.register("airports", AirportViewSet)
router.register("airplane-types", AirplaneTypeViewSet)
router.register("airplanes", AirplaneViewSet)
router.register("crew", CrewViewSet)

urlpatterns = router.urls
