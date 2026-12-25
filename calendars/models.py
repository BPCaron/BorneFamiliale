from django.db import models


class Calendar(models.Model):
    remote_id = models.CharField(max_length=200, unique=True)
    name = models.CharField(max_length=200)
    url = models.URLField(max_length=500)
    components = models.JSONField(default=list)
    is_active = models.BooleanField(default=True)
    last_sync = models.DateTimeField(null=True, blank=True)

    def __str__(self):
        return self.name

class Event(models.Model):
    calendar = models.ForeignKey(Calendar, related_name="events", on_delete=models.CASCADE)
    uid = models.CharField(max_length=260)
    title = models.CharField(max_length=200, blank=True, default='')
    location = models.CharField(max_length=200, blank=True, default='')
    description = models.TextField(blank=True, default='')
    start = models.DateTimeField(null=True, blank=True)
    end = models.DateTimeField(null=True, blank=True)
    start_date = models.DateField(null=True, blank=True)
    end_date = models.DateField(null=True, blank=True)
    is_all_day = models.BooleanField(default=False)
    is_recurring = models.BooleanField(default=False)
    rrule = models.TextField(blank=True, default='')
    recurrence_id = models.CharField(max_length=200, blank=True, default='')
    remote_url = models.URLField(max_length=500)
    raw_data = models.TextField()
    etag = models.CharField(max_length=200, blank=True, default='')

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["calendar", "uid", "recurrence_id"],
                name="unique_event"
            )
        ]

    def __str__(self):
        return self.title