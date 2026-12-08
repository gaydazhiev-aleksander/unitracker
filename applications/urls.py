from django.urls import path

from applications.views import (
    ApplicationListView,
    ApplicationCreateView,
    SharedApplicationListView,
    ApplicationDetailView,
    ApplicationUpdateView,
    ApplicationDeleteView,
    StatementDownloadView,
)

urlpatterns = [
    path('', ApplicationListView.as_view(), name='application-list'),
    path('add/', ApplicationCreateView.as_view(), name='application-create'),
    path('shared/', SharedApplicationListView.as_view(), name='application-shared'),
    path('<int:pk>/', ApplicationDetailView.as_view(), name='application-detail'),
    path('<int:pk>/edit/', ApplicationUpdateView.as_view(), name='application-update'),
    path('<int:pk>/delete/', ApplicationDeleteView.as_view(), name='application-delete'),
    path('<int:pk>/statement/', StatementDownloadView.as_view(), name='application-statement'),
]