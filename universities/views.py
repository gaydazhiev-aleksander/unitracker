from django.contrib import messages
from django.contrib.auth.mixins import PermissionRequiredMixin
from django.core.exceptions import PermissionDenied
from django.db.models import Count, Q, ProtectedError
from django.shortcuts import get_object_or_404, redirect
from django.urls import reverse_lazy
from django.views.generic import ListView, DetailView, CreateView, UpdateView, DeleteView

from universities.forms import UniversityForm, ProgrammeForm, UniversityFilterForm
from universities.models import University, Programme


class UniversityOwnerMixin:
    @staticmethod
    def can_manage(user, university):
        return user.is_superuser or university.created_by_id == user.pk

    def get_owned_universities(self):
        if self.request.user.is_superuser:
            return University.objects.all()
        return University.objects.filter(created_by=self.request.user)

    def get_owned_programmes(self):
        programmes = Programme.objects.select_related('university')

        if self.request.user.is_superuser:
            return programmes
        return programmes.filter(university__created_by=self.request.user)


class UniversityListView(ListView):
    model = University
    template_name = 'universities/university_list.html'
    context_object_name = 'universities'
    paginate_by = 9

    def get_queryset(self):
        queryset = University.objects.annotate(
            programme_count=Count('programmes', distinct=True),
        ).order_by('name')

        self.filter_form = UniversityFilterForm(self.request.GET or None)

        if self.filter_form.is_valid():
            q = self.filter_form.cleaned_data.get('q')
            country = self.filter_form.cleaned_data.get('country')
            subject = self.filter_form.cleaned_data.get('subject')
            sort = self.filter_form.cleaned_data.get('sort')

            if q:
                queryset = queryset.filter(Q(name__icontains=q) | Q(city__icontains=q))

            if country:
                queryset = queryset.filter(country__icontains=country)

            if subject:
                queryset = queryset.filter(programmes__subjects=subject).distinct()

            if sort:
                queryset = queryset.order_by(sort)

        return queryset

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['filter_form'] = getattr(self, 'filter_form', None) or UniversityFilterForm(self.request.GET or None)
        return context


class UniversityDetailView(DetailView):
    template_name = 'universities/university_detail.html'
    context_object_name = 'university'
    queryset = University.objects.prefetch_related('programmes__subjects')

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        user = self.request.user
        context['can_manage'] = user.is_authenticated and UniversityOwnerMixin.can_manage(user, self.object)
        return context


class UniversityCreateView(PermissionRequiredMixin, CreateView):
    permission_required = 'universities.add_university'
    form_class = UniversityForm
    template_name = 'universities/university_form.html'

    def form_valid(self, form):
        form.instance.created_by = self.request.user
        messages.success(self.request, f'{form.instance.name} was added.')
        return super().form_valid(form)


class UniversityUpdateView(PermissionRequiredMixin, UniversityOwnerMixin, UpdateView):
    permission_required = 'universities.change_university'
    form_class = UniversityForm
    template_name = 'universities/university_form.html'

    def get_queryset(self):
        return self.get_owned_universities()

    def form_valid(self, form):
        messages.success(self.request, f'{form.instance.name} was updated.')
        return super().form_valid(form)


class UniversityDeleteView(PermissionRequiredMixin, UniversityOwnerMixin, DeleteView):
    permission_required = 'universities.delete_university'
    template_name = 'universities/university_confirm_delete.html'
    context_object_name = 'university'
    success_url = reverse_lazy('university-list')
    PROTECTED_MESSAGE = "This university can't be deleted because students are tracking its programmes."

    def get_queryset(self):
        return self.get_owned_universities()

    def form_valid(self, form):
        try:
            response = super().form_valid(form)
        except ProtectedError:
            messages.error(self.request, self.PROTECTED_MESSAGE)
            return redirect(self.object.get_absolute_url())

        messages.success(self.request, f'{self.object.name} was deleted.')
        return response


class UniversityContextMixin:
    def dispatch(self, request, *args, **kwargs):
        self.university = get_object_or_404(University, pk=kwargs['university_pk'])

        if request.user.is_authenticated and not UniversityOwnerMixin.can_manage(request.user, self.university):
            raise PermissionDenied

        return super().dispatch(request, *args, **kwargs)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['university'] = self.university
        return context

    def get_success_url(self):
        return self.university.get_absolute_url()


class ProgrammeCreateView(PermissionRequiredMixin, UniversityContextMixin, CreateView):
    permission_required = 'universities.add_programme'
    form_class = ProgrammeForm
    template_name = 'universities/programme_form.html'

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs['instance'] = Programme(university=self.university)
        return kwargs

    def form_valid(self, form):
        messages.success(self.request, f'{form.instance.name} was added to {self.university.name}.')
        return super().form_valid(form)


class ProgrammeUpdateView(PermissionRequiredMixin, UniversityOwnerMixin, UpdateView):
    permission_required = 'universities.change_programme'
    form_class = ProgrammeForm
    template_name = 'universities/programme_form.html'

    def get_queryset(self):
        return self.get_owned_programmes()

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['university'] = self.object.university
        return context

    def get_success_url(self):
        return self.object.university.get_absolute_url()

    def form_valid(self, form):
        messages.success(self.request, f'{form.instance.name} was updated.')
        return super().form_valid(form)


class ProgrammeDeleteView(PermissionRequiredMixin, UniversityOwnerMixin, DeleteView):
    permission_required = 'universities.delete_programme'
    template_name = 'universities/programme_confirm_delete.html'
    context_object_name = 'programme'
    PROTECTED_MESSAGE = "This programme can't be deleted because students are tracking it."

    def get_queryset(self):
        return self.get_owned_programmes()

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['university'] = self.object.university
        return context

    def get_success_url(self):
        return self.object.university.get_absolute_url()

    def form_valid(self, form):
        try:
            response = super().form_valid(form)
        except ProtectedError:
            messages.error(self.request, self.PROTECTED_MESSAGE)
            return redirect(self.object.university.get_absolute_url())

        messages.success(self.request, f'{self.object.name} was deleted.')
        return response