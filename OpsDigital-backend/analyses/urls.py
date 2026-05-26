"""
URLs de l'API Analyses du laboratoire.
"""
from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import AnalyseLaboratoireViewSet

router = DefaultRouter()
router.register(r'analyses-laboratoire', AnalyseLaboratoireViewSet, basename='analyses-laboratoire')

urlpatterns = [
    path('', include(router.urls)),
]
