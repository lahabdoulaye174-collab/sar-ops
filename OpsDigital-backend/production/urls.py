from rest_framework.routers import DefaultRouter

from .views import ProductionPointViewSet


router = DefaultRouter()
router.register(r'production', ProductionPointViewSet, basename='production')

urlpatterns = router.urls
