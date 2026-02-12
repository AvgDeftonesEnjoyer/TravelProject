from django.urls import path, include
from rest_framework.routers import DefaultRouter
from app.places.views import ProjectPlaceViewSet

router = DefaultRouter()
router.register(
    r'projects/(?P<project_pk>\d+)/places',
    ProjectPlaceViewSet,
    basename='project-place'
)

urlpatterns = [
    path('', include(router.urls)),
]
