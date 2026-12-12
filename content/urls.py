from django.urls import path

from .views import ContentDetailView, ContentListCreateView, ContentBulkCreateView

urlpatterns = [
    path("bulk/", ContentBulkCreateView.as_view(), name="content-bulk"),
    path("", ContentListCreateView.as_view(), name="content-list"),
    path("<str:content_id>/", ContentDetailView.as_view(), name="content-detail"),
]
