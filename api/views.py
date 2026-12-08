from rest_framework import viewsets
from rest_framework.permissions import AllowAny, IsAuthenticated

from api.permissions import IsOwner
from api.serializers import UniversitySerializer, ApplicationSerializer
from applications.models import Application
from universities.models import University


class UniversityViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = University.objects.prefetch_related('programmes__subjects').order_by('name')
    serializer_class = UniversitySerializer
    permission_classes = [AllowAny]


class ApplicationViewSet(viewsets.ModelViewSet):
    serializer_class = ApplicationSerializer
    permission_classes = [IsAuthenticated, IsOwner]

    def get_queryset(self):
        return (
            Application.objects
            .filter(student=self.request.user)
            .select_related('programme__university')
        )

    def perform_create(self, serializer):
        serializer.save(student=self.request.user)