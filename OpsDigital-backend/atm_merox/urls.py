from rest_framework.routers import DefaultRouter

from .views import AtmMeroxPointViewSet


router = DefaultRouter()
router.register(r'atm-merox', AtmMeroxPointViewSet, basename='atm-merox')

urlpatterns = router.urls
