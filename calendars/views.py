from datetime import date, datetime, time
from django.db.models import Q, F
from django.utils import timezone
from rest_framework import viewsets
from rest_framework.exceptions import ValidationError
from rest_framework.response import Response

from .models import Calendar, Event
from .serializers import CalendarSerializer, EventSerializer, EventOccurrenceSerializer
from calendars.services.recurrence import expand_event
from calendars.utils import event_sort_key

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

        queryset = self.get_queryset()
        serializer = self.get_serializer(queryset, many=True)
        events = list(serializer.data)

        recurring_events = Event.objects.filter(
            is_recurring=True,
            recurrence_id=""
        )
        for recurring_event in recurring_events:
            occurrences = expand_event(
                recurring_event,
                start_with_time,
                end_with_time
            )
            serializer = EventOccurrenceSerializer(occurrences, many=True)
            events.extend(serializer.data)

        events.sort(key=event_sort_key)

        return Response(events)


    def get_queryset(self):
        queryset = super().get_queryset()

        if not hasattr(self, "start_filter"):
            return queryset

        queryset = queryset.filter(
            is_recurring=False,
            recurrence_id=""
        )

        queryset = queryset.filter(
            (Q(start_date__lt=self.end_filter) & Q(end_date__gt=self.start_filter)) |
            (Q(start__lt=self.end_with_time) & Q(end__gt=self.start_with_time)) |
            (Q(end = F("start")) & Q(start__gte=self.start_with_time) & Q(start__lt=self.end_with_time))
        )

        return queryset

