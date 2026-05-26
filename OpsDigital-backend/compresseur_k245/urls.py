from rest_framework.routers import DefaultRouter

from .views import CompresseurK245PointViewSet


router = DefaultRouter()
router.register(r'compresseur-k245', CompresseurK245PointViewSet, basename='compresseur-k245')

urlpatterns = router.urls
