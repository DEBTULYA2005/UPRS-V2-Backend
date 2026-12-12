from django.urls import path

from .views import EventCreateView, EventBulkCreateView

urlpatterns = [path("bulk/", EventBulkCreateView.as_view(), name="event-bulk"), path("", EventCreateView.as_view(), name="event-create")]
