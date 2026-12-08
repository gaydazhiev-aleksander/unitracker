import os

from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin
from django.db.models import Q
from django.http import FileResponse, Http404
from django.shortcuts import get_object_or_404
from django.urls import reverse_lazy
from django.views import View
from django.views.generic import ListView, DetailView, CreateView, UpdateView, DeleteView

from accounts.signals import MENTORS_GROUP
from applications.forms import ApplicationForm
from applications.models import Application


class StudentApplicationsMixin(LoginRequiredMixin):
    def get_queryset(self):
        return (
            Application.objects
            .filter(student=self.request.user)
            .select_related('programme__university')
        )


class VisibleApplicationsMixin(LoginRequiredMixin):
    def get_queryset(self):
        return (
            Application.objects
            .filter(Q(student=self.request.user) | Q(shared_with=self.request.user))
            .select_related('programme__university', 'student')
            .distinct()
        )


class ApplicationListView(StudentApplicationsMixin, ListView):
    template_name = 'applications/application_list.html'
    context_object_name = 'applications'

    def get_current_status(self):
        status = self.request.GET.get('status', '')
        if status in Application.Status.values:
            return status
        return ''

    def get_queryset(self):
        queryset = super().get_queryset()
        status = self.get_current_status()

        if status:
            queryset = queryset.filter(status=status)

        return queryset

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['status_choices'] = Application.Status.choices
        context['current_status'] = self.get_current_status()
        context['is_shared_view'] = False
        return context


class SharedApplicationListView(LoginRequiredMixin, UserPassesTestMixin, ListView):
    template_name = 'applications/application_list.html'
    context_object_name = 'applications'

    def test_func(self):
        return self.request.user.groups.filter(name=MENTORS_GROUP).exists()

    def get_queryset(self):
        return (
            Application.objects
            .filter(shared_with=self.request.user)
            .select_related('programme__university', 'student')
        )

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['is_shared_view'] = True
        return context


class ApplicationDetailView(VisibleApplicationsMixin, DetailView):
    template_name = 'applications/application_detail.html'
    context_object_name = 'application'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['is_owner'] = self.object.student == self.request.user
        return context


class ApplicationCreateView(LoginRequiredMixin, CreateView):
    form_class = ApplicationForm
    template_name = 'applications/application_form.html'

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs['instance'] = Application(student=self.request.user)
        return kwargs

    def get_initial(self):
        initial = super().get_initial()
        programme_id = self.request.GET.get('programme', '')

        if programme_id.isdigit():
            initial['programme'] = int(programme_id)

        return initial

    def form_valid(self, form):
        messages.success(self.request, f'You are now tracking {form.instance.programme}.')
        return super().form_valid(form)


class ApplicationUpdateView(StudentApplicationsMixin, UpdateView):
    form_class = ApplicationForm
    template_name = 'applications/application_form.html'

    def form_valid(self, form):
        messages.success(self.request, 'Application updated.')
        return super().form_valid(form)


class ApplicationDeleteView(StudentApplicationsMixin, DeleteView):
    template_name = 'applications/application_confirm_delete.html'
    context_object_name = 'application'
    success_url = reverse_lazy('application-list')

    def form_valid(self, form):
        messages.success(self.request, f'You stopped tracking {self.object.programme}.')
        return super().form_valid(form)


class StatementDownloadView(VisibleApplicationsMixin, View):
    def get(self, request, pk):
        application = get_object_or_404(self.get_queryset(), pk=pk)

        if not application.personal_statement:
            raise Http404('This application has no personal statement.')

        return FileResponse(
            application.personal_statement.open('rb'),
            as_attachment=True,
            filename=os.path.basename(application.personal_statement.name),
        )