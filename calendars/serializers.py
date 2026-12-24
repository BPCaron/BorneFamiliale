from rest_framework import serializers
from .models import Calendar, Event

class CalendarSerializer(serializers.ModelSerializer):
    class Meta:
        model = Calendar
        fields = ['id', 'name', 'components','is_active', 'last_sync']

class EventSerializer(serializers.ModelSerializer):
    class Meta:
        model = Event
        fields = [
            'id',
            'calendar',
            'title',
            'location',
            'description',
            'start',
            'end',
            'start_date',
            'end_date',
            'is_all_day'
        ]