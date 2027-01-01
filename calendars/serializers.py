from rest_framework import serializers

from .models import Calendar, Event

# Ces champs sont décrits côté React dans web/app/types/calendar.ts.
# Une modification ici doit être reportée là-bas.


class CalendarSerializer(serializers.ModelSerializer):
    effective_name = serializers.CharField(read_only=True)

    class Meta:
        model = Calendar
        fields = [
            "id",
            "display_name",
            "effective_name",
            "name",
            "components",
            "is_active",
            "last_sync",
            "color",
            "text_color",
        ]


class EventSerializer(serializers.ModelSerializer):
    """Événement simple, lu directement dans la base."""

    class Meta:
        model = Event
        fields = [
            "id",
            "calendar",
            "title",
            "location",
            "description",
            "start",
            "end",
            "start_date",
            "end_date",
            "is_all_day",
            "is_recurring",
            "recurrence_id",
        ]


class EventOccurrenceSerializer(serializers.Serializer):
    """
    Occurrence calculée d'une série, sous forme de dictionnaire.

    Elle n'existe pas dans la base, d'où un Serializer simple. Ses champs
    doivent rester identiques à ceux d'EventSerializer, car l'API mélange les
    deux dans la même liste.
    """

    id = serializers.IntegerField()
    calendar = serializers.IntegerField()
    title = serializers.CharField(allow_blank=True)
    location = serializers.CharField(allow_blank=True)
    description = serializers.CharField(allow_blank=True)
    start = serializers.DateTimeField(allow_null=True)
    end = serializers.DateTimeField(allow_null=True)
    start_date = serializers.DateField(allow_null=True)
    end_date = serializers.DateField(allow_null=True)
    is_all_day = serializers.BooleanField()
    is_recurring = serializers.BooleanField()
    recurrence_id = serializers.CharField(allow_blank=True)
