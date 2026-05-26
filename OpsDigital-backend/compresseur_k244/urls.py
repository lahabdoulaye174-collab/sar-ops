from rest_framework.routers import DefaultRouter

from .views import CompresseurK244PointViewSet


router = DefaultRouter()
router.register(r'compresseur-k244', CompresseurK244PointViewSet, basename='compresseur-k244')

urlpatterns = router.urls
