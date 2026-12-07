from django import forms

from common.forms import BootstrapFormMixin
from universities.models import University, Programme, Subject


class UniversityForm(BootstrapFormMixin, forms.ModelForm):
    class Meta:
        model = University
        fields = ('name', 'country', 'city', 'website', 'description', 'logo')
        labels = {
            'name': 'University name',
            'country': 'Country',
            'city': 'City',
            'website': 'Website',
            'description': 'Description',
            'logo': 'Logo',
        }
        widgets = {
            'name': forms.TextInput(attrs={'placeholder': 'e.g. University College London'}),
            'country': forms.TextInput(attrs={'placeholder': 'e.g. United Kingdom'}),
            'city': forms.TextInput(attrs={'placeholder': 'e.g. London'}),
            'website': forms.URLInput(attrs={'placeholder': 'e.g. https://www.ucl.ac.uk'}),
            'description': forms.Textarea(attrs={'rows': 4, 'placeholder': 'A short overview of the university'}),
        }


class ProgrammeForm(BootstrapFormMixin, forms.ModelForm):
    DUPLICATE_MESSAGE = 'This university already has this programme at this degree level.'

    university = forms.CharField(
        disabled=True,
        required=False,
        label='University',
    )

    field_order = (
        'university',
        'name',
        'degree_type',
        'duration_years',
        'application_deadline',
        'statement_char_limit',
        'entry_requirements',
        'subjects',
    )

    class Meta:
        model = Programme
        fields = (
            'name',
            'degree_type',
            'duration_years',
            'application_deadline',
            'statement_char_limit',
            'entry_requirements',
            'subjects',
        )
        labels = {
            'name': 'Programme name',
            'degree_type': 'Degree type',
            'duration_years': 'Duration (years)',
            'application_deadline': 'Application deadline',
            'statement_char_limit': 'Personal statement limit (characters)',
            'entry_requirements': 'Entry requirements',
            'subjects': 'Subjects',
        }
        widgets = {
            'name': forms.TextInput(attrs={'placeholder': 'e.g. Computer Science'}),
            'duration_years': forms.NumberInput(attrs={'placeholder': 'e.g. 3'}),
            'application_deadline': forms.DateInput(attrs={'type': 'date'}),
            'statement_char_limit': forms.NumberInput(attrs={'placeholder': 'e.g. 4000'}),
            'entry_requirements': forms.Textarea(attrs={'rows': 3, 'placeholder': 'e.g. A*AA including Maths'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        if self.instance.university_id:
            self.fields['university'].initial = self.instance.university.name

    def clean(self):
        cleaned_data = super().clean()

        name = cleaned_data.get('name')
        degree_type = cleaned_data.get('degree_type')
        university_id = self.instance.university_id

        if name and degree_type and university_id:
            duplicate_exists = (
                Programme.objects
                .filter(
                    university_id=university_id,
                    name__iexact=name,
                    degree_type=degree_type,
                )
                .exclude(pk=self.instance.pk)
                .exists()
            )
            if duplicate_exists:
                raise forms.ValidationError(self.DUPLICATE_MESSAGE)

        return cleaned_data


class UniversityFilterForm(BootstrapFormMixin, forms.Form):
    SORT_CHOICES = (
        ('name', 'Name (A–Z)'),
        ('-name', 'Name (Z–A)'),
        ('-programme_count', 'Most programmes'),
        ('-created_at', 'Newest'),
    )

    q = forms.CharField(
        required=False,
        label='Search',
        widget=forms.TextInput(attrs={'placeholder': 'Name or city'}),
    )
    country = forms.CharField(
        required=False,
        label='Country',
        widget=forms.TextInput(attrs={'placeholder': 'e.g. United Kingdom'}),
    )
    subject = forms.ModelChoiceField(
        queryset=Subject.objects.all(),
        required=False,
        empty_label='All subjects',
        label='Subject',
    )
    sort = forms.ChoiceField(
        choices=SORT_CHOICES,
        required=False,
        label='Sort by',
    )