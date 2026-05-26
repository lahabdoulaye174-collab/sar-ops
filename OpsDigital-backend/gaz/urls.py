from rest_framework.routers import DefaultRouter

from .views import GazPointViewSet


router = DefaultRouter()
router.register(r'gaz', GazPointViewSet, basename='gaz')

urlpatterns = router.urls
