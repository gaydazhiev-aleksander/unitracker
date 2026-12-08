from django import forms
from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import UploadedFile
from django.utils import timezone

from accounts.signals import MENTORS_GROUP
from applications.models import Application
from common.forms import BootstrapFormMixin
from universities.models import Programme


class ApplicationForm(BootstrapFormMixin, forms.ModelForm):
    MAX_STATEMENT_SIZE_MB = 5
    DUPLICATE_MESSAGE = 'You are already tracking this programme.'

    class Meta:
        model = Application
        fields = ('programme', 'status', 'personal_statement', 'notes', 'shared_with')
        labels = {
            'programme': 'Programme',
            'status': 'Status',
            'personal_statement': 'Personal statement',
            'notes': 'Notes',
            'shared_with': 'Share with mentors',
        }
        help_texts = {
            'personal_statement': 'PDF, DOCX or TXT, up to 5 MB.',
            'shared_with': 'Mentors you choose can view this application.',
        }
        widgets = {
            'notes': forms.Textarea(attrs={'rows': 4, 'placeholder': 'Anything to remember about this application'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        programmes = Programme.objects.select_related('university')

        self.fields['shared_with'].queryset = get_user_model().objects.filter(
            groups__name=MENTORS_GROUP,
        )

        if self.instance.pk:
            self.fields['programme'].queryset = programmes
            self.fields['programme'].disabled = True
        else:
            self.fields['programme'].queryset = programmes.filter(
                application_deadline__gte=timezone.localdate(),
            )

    def clean_personal_statement(self):
        statement = self.cleaned_data.get('personal_statement')
        max_size_bytes = self.MAX_STATEMENT_SIZE_MB * 1024 * 1024

        if isinstance(statement, UploadedFile) and statement.size > max_size_bytes:
            raise forms.ValidationError(
                f'The file must be smaller than {self.MAX_STATEMENT_SIZE_MB} MB.',
            )

        return statement

    def clean(self):
        cleaned_data = super().clean()

        programme = cleaned_data.get('programme')
        student_id = self.instance.student_id

        if programme and student_id:
            duplicate_exists = (
                Application.objects
                .filter(student_id=student_id, programme=programme)
                .exclude(pk=self.instance.pk)
                .exists()
            )
            if duplicate_exists:
                raise forms.ValidationError(self.DUPLICATE_MESSAGE)

        return cleaned_data