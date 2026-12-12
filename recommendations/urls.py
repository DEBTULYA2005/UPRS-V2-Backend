from django.urls import path

from .views import PersonalizedRecommendationView, SimilarContentView, PopularContentView, RecentContentView, CategoryContentView

urlpatterns = [
    path("popular/", PopularContentView.as_view(), name="recommendations-popular"),
    path("recent/", RecentContentView.as_view(), name="recommendations-recent"),
    path("category/", CategoryContentView.as_view(), name="recommendations-category"),
    path("", PersonalizedRecommendationView.as_view(), name="recommendations"),
    path("similar/", SimilarContentView.as_view(), name="recommendations-similar"),
]
