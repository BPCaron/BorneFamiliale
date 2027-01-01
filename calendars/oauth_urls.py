from django.urls import path

from . import oauth_views

app_name = "google_oauth"

urlpatterns = [
    path("connect/", oauth_views.google_connect, name="connect"),
    path("callback/", oauth_views.google_callback, name="callback"),
    path("result/", oauth_views.google_result, name="result"),
]
