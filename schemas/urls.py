from django.urls import path
from .views import TemplateListView, SchemaListCreateView, SchemaPublishView
urlpatterns=[
 path("schema-templates/",TemplateListView.as_view()),
 path("applications/<int:app_id>/schemas/",SchemaListCreateView.as_view()),
 path("applications/<int:app_id>/schemas/<int:schema_id>/publish/",SchemaPublishView.as_view()),
]
