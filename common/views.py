from django.utils import timezone
from django.views.generic import TemplateView

from universities.models import University, Programme


class HomeView(TemplateView):
    template_name = 'common/home.html'
    UPCOMING_LIMIT = 5

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['university_count'] = University.objects.count()
        context['programme_count'] = Programme.objects.count()
        context['upcoming_programmes'] = (
            Programme.objects
            .filter(application_deadline__gte=timezone.localdate())
            .select_related('university')
            .order_by('application_deadline')[:self.UPCOMING_LIMIT]
        )
        return context