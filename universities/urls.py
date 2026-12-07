from django.urls import path

from universities.views import (
    UniversityListView,
    UniversityCreateView,
    UniversityDetailView,
    UniversityUpdateView,
    UniversityDeleteView,
    ProgrammeCreateView,
    ProgrammeUpdateView,
    ProgrammeDeleteView,
)

urlpatterns = [
    path('', UniversityListView.as_view(), name='university-list'),
    path('add/', UniversityCreateView.as_view(), name='university-create'),
    path('<int:pk>/', UniversityDetailView.as_view(), name='university-detail'),
    path('<int:pk>/edit/', UniversityUpdateView.as_view(), name='university-update'),
    path('<int:pk>/delete/', UniversityDeleteView.as_view(), name='university-delete'),
    path('<int:university_pk>/programmes/add/', ProgrammeCreateView.as_view(), name='programme-create'),
    path('programmes/<int:pk>/edit/', ProgrammeUpdateView.as_view(), name='programme-update'),
    path('programmes/<int:pk>/delete/', ProgrammeDeleteView.as_view(), name='programme-delete'),
]