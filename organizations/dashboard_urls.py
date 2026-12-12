from django.urls import path
from .dashboard_views import DashboardContentListCreateView, DashboardContentDetailView, DashboardOverviewView, DashboardInteractionsView, DashboardRecommendationTestView, DashboardCSVImportView
urlpatterns=[
 path("applications/<int:app_id>/content/",DashboardContentListCreateView.as_view()),
 path("applications/<int:app_id>/content/import-csv/",DashboardCSVImportView.as_view()),
 path("applications/<int:app_id>/content/<str:content_id>/",DashboardContentDetailView.as_view()),
 path("applications/<int:app_id>/analytics/overview/",DashboardOverviewView.as_view()),
 path("applications/<int:app_id>/interactions/",DashboardInteractionsView.as_view()),
 path("applications/<int:app_id>/recommendations/test/",DashboardRecommendationTestView.as_view()),
]
