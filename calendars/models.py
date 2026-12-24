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
