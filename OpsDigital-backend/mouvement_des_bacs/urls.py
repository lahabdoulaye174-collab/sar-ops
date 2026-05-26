from rest_framework.routers import DefaultRouter

from .views import MouvementBacsPointViewSet, BacTagConfigViewSet


router = DefaultRouter()
router.register(r'mouvement-des-bacs', MouvementBacsPointViewSet, basename='mouvement-des-bacs')
router.register(r'bac-tag-configs', BacTagConfigViewSet, basename='bac-tag-configs')

urlpatterns = router.urls
