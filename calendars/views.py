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

# Les commentaires des vues sont en # et non en docstring : l'API navigable de
# DRF affiche publiquement les docstrings.

# Tous les calendriers, inactifs compris : l'interface fait le tri.
class CalendarViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = Calendar.objects.all()
    serializer_class = CalendarSerializer



# Événements des calendriers actifs. La liste exige une période :
#   /api/events/?start=2027-01-11&end=2027-01-18&calendars=1,4
# start est inclus, end est exclu, calendars est facultatif.
class EventViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = Event.objects.filter(calendar__is_active=True)
    serializer_class = EventSerializer

    def list(self, request, *args, **kwargs):
        # 1. Lire et valider les paramètres.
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

        # Les journées entières se comparent à des dates, les autres à des
        # instants : minuit à Toronto.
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

        # get_queryset() ne reçoit pas de paramètres : on lui transmet la
        # période par l'instance, créée à neuf pour chaque requête.
        self.start_filter = start_filter
        self.end_filter = end_filter
        self.start_with_time = start_with_time
        self.end_with_time = end_with_time
        self.calendars_ids = calendars_ids

        # 2. Événements simples, filtrés par la base.
        queryset = self.get_queryset()
        serializer = self.get_serializer(queryset, many=True)
        events = list(serializer.data)

        # 3. Séries : toutes sont examinées, car une série commencée il y a
        # des années peut avoir une occurrence dans la période.
        #
        # Une série et ses exceptions partagent le même raw_data. On ne
        # déploie donc chaque ressource qu'une fois, sinon les occurrences
        # sortiraient en double.
        processed_resources = set()

        # La série passe avant ses exceptions : c'est son id qui est utilisé.
        # Une exception reçue sans sa série est traitée aussi.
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

        # 4. Réunir et trier les deux sources.
        events.sort(key=event_sort_key)

        return Response(events)


    def get_queryset(self):
        queryset = super().get_queryset()

        # Consultation d'un seul événement : aucune période à appliquer.
        if not hasattr(self, "start_filter"):
            return queryset

        queryset = queryset.filter(
            is_recurring=False,
            recurrence_id=""
        )

        queryset = queryset.filter(
            # Deux périodes se chevauchent si chacune commence avant la fin de
            # l'autre. La 3e ligne ajoute les événements sans durée (fin = début),
            # que cette règle manquerait à minuit pile.
            (Q(start_date__lt=self.end_filter) & Q(end_date__gt=self.start_filter)) |
            (Q(start__lt=self.end_with_time) & Q(end__gt=self.start_with_time)) |
            (Q(end = F("start")) & Q(start__gte=self.start_with_time) & Q(start__lt=self.end_with_time))
        )

        if self.calendars_ids is not None:
            queryset = queryset.filter(calendar_id__in=self.calendars_ids)

        return queryset

