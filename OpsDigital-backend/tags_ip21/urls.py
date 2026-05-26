from rest_framework.routers import DefaultRouter
from .views import TagsIp21ViewSet

router = DefaultRouter()
router.register(r'tags-ip21', TagsIp21ViewSet, basename='tags-ip21')

urlpatterns = router.urls
