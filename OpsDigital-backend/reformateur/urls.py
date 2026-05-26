from rest_framework.routers import DefaultRouter

from .views import ReformateurPointViewSet


router = DefaultRouter()
router.register(r'reformateur', ReformateurPointViewSet, basename='reformateur')

urlpatterns = router.urls

