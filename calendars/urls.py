from rest_framework.routers import DefaultRouter

from .views import CalendarViewSet, EventViewSet

# Le routeur crée les adresses de liste et de détail de chaque ViewSet.
router = DefaultRouter()

router.register("calendars", CalendarViewSet)
router.register("events", EventViewSet)


urlpatterns = router.urls
