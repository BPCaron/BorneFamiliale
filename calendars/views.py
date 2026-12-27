from datetime import date, datetime, time, timedelta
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
    queryset = Event.objects.filter(calendar__is_active=True)
    serializer_class = EventSerializer

    def list(self, request, *args, **kwargs):
        start = request.query_params.get("start")
        end = request.query_params.get("end")
        calendars = request.query_params.get("calendars")

        if (not start or not end):
            raise ValidationError("Une date de début et de fin doivent être fournis.")

        try:
            start_filter = date.fromisoformat(start)
            end_filter = date.fromisoformat(end)
        except (ValueError, TypeError):
            raise ValidationError("La date doit être de format date")

        if end_filter <= start_filter:
            raise ValidationError("La date de fin doit plus grande que celle du début.")

        if end_filter - start_filter > timedelta(days=366):
            raise ValidationError("Il n'est possible d'extraire qu'un maximum de 366 jours.")

        start_with_time = datetime.combine(start_filter, time.min)
        end_with_time = datetime.combine(end_filter, time.min)

        start_with_time = timezone.make_aware(start_with_time)
        end_with_time = timezone.make_aware(end_with_time)

        calendars_ids = None

        if calendars is not None:
            try:
                calendars_ids = [int(calendar_id) for calendar_id in calendars.split(",")]
            except (ValueError):
                raise ValidationError("Les ids de calendrier doivent être des entier.")

        self.start_filter = start_filter
        self.end_filter = end_filter
        self.start_with_time = start_with_time
        self.end_with_time = end_with_time
        self.calendars_ids = calendars_ids

        queryset = self.get_queryset()
        serializer = self.get_serializer(queryset, many=True)
        events = list(serializer.data)

        processed_resources = set()

        recurring_events = super().get_queryset().filter(
            Q(is_recurring=True) | ~Q(recurrence_id="")
        ).order_by("-is_recurring", "id")

        if self.calendars_ids is not None:
            recurring_events = recurring_events.filter(
                calendar_id__in=self.calendars_ids
            )

        for recurring_event in recurring_events:
            key = (recurring_event.calendar_id, recurring_event.remote_url)

            if key in processed_resources:
                continue
            if key not in processed_resources:
                occurrences = expand_event(
                    recurring_event,
                    start_with_time,
                    end_with_time
                )
                processed_resources.add(key)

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

        if self.calendars_ids is not None:
            queryset = queryset.filter(calendar_id__in=self.calendars_ids)

        return queryset

