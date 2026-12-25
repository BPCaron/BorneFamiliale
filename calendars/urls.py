from rest_framework.routers import DefaultRouter
from .views import CalendarViewSet, EventViewSet

router = DefaultRouter()

router.register("calendars", CalendarViewSet)
router.register("events", EventViewSet)


urlpatterns = router.urls