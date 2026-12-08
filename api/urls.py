from rest_framework.routers import DefaultRouter

from api.views import UniversityViewSet, ApplicationViewSet

router = DefaultRouter()
router.register('universities', UniversityViewSet, basename='api-university')
router.register('applications', ApplicationViewSet, basename='api-application')

urlpatterns = router.urls