from rest_framework import viewsets
from .models import Calendar, Event
from .serializers import CalendarSerializer, EventSerializer
from django.db.models import Q, F
from datetime import date, datetime, time
from django.utils import timezone
from rest_framework.exceptions import ValidationError


class CalendarViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = Calendar.objects.all()
    serializer_class = CalendarSerializer



class EventViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = Event.objects.all()
    serializer_class = EventSerializer

    def list(self, request, *args, **kwargs):
        start = request.query_params.get("start")
        end = request.query_params.get("end")

        if (not start or not end):
            raise ValidationError("Une date de début et de fin doivent être fournis.")

        try:
            start_filter = date.fromisoformat(start)
            end_filter = date.fromisoformat(end)
        except (ValueError, TypeError):
            raise ValidationError("La date doit être de format date")

        if end_filter <= start_filter:
            raise ValidationError("La date de fin doit plus grande que celle du début.")

        start_with_time = datetime.combine(start_filter, time.min)
        end_with_time = datetime.combine(end_filter, time.min)

        start_with_time = timezone.make_aware(start_with_time)
        end_with_time = timezone.make_aware(end_with_time)

        self.start_filter = start_filter
        self.end_filter = end_filter
        self.start_with_time = start_with_time
        self.end_with_time = end_with_time

        return super().list(request, *args, **kwargs)


    def get_queryset(self):
        queryset = super().get_queryset()

        if not hasattr(self, "start_filter"):
            return queryset

        queryset = queryset.filter(
            (Q(start_date__lt=self.end_filter) & Q(end_date__gt=self.start_filter)) |
            (Q(start__lt=self.end_with_time) & Q(end__gt=self.start_with_time)) |
            (Q(end = F("start")) & Q(start__gte=self.start_with_time) & Q(start__lt=self.end_with_time))
        )

        return queryset

