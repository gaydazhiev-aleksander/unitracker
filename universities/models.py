from django.conf import settings
from django.core.validators import MinValueValidator, MaxValueValidator
from django.db import models
from django.urls import reverse
from django.utils import timezone


class Subject(models.Model):
    name = models.CharField(
        max_length=60,
        unique=True,
        error_messages={
            'unique': 'This subject already exists.',
        },
    )
    slug = models.SlugField(
        max_length=60,
        unique=True,
        error_messages={
            'unique': 'A subject with this slug already exists.',
        },
    )

    class Meta:
        ordering = ['name']

    def __str__(self):
        return self.name


class University(models.Model):
    name = models.CharField(
        max_length=150,
        unique=True,
        error_messages={
            'unique': 'A university with this name already exists.',
        },
    )
    country = models.CharField(
        max_length=60,
    )
    city = models.CharField(
        max_length=80,
    )
    website = models.URLField(
        blank=True,
    )
    description = models.TextField(
        blank=True,
    )
    logo = models.ImageField(
        upload_to='universities/logos/',
        blank=True,
        null=True,
    )
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='created_universities',
    )
    created_at = models.DateTimeField(
        auto_now_add=True,
    )

    class Meta:
        ordering = ['name']
        verbose_name_plural = 'universities'

    def __str__(self):
        return self.name

    def get_absolute_url(self):
        return reverse('university-detail', kwargs={'pk': self.pk})


class Programme(models.Model):
    MIN_DURATION_YEARS = 1
    MAX_DURATION_YEARS = 7

    class DegreeType(models.TextChoices):
        FOUNDATION = 'foundation', 'Foundation'
        BACHELOR = 'bachelor', 'Bachelor'
        MASTER = 'master', 'Master'

    university = models.ForeignKey(
        University,
        on_delete=models.CASCADE,
        related_name='programmes',
    )
    name = models.CharField(
        max_length=150,
    )
    degree_type = models.CharField(
        max_length=20,
        choices=DegreeType.choices,
    )
    duration_years = models.PositiveSmallIntegerField(
        validators=[
            MinValueValidator(
                MIN_DURATION_YEARS,
                message=f'Duration must be at least {MIN_DURATION_YEARS} year.',
            ),
            MaxValueValidator(
                MAX_DURATION_YEARS,
                message=f"Duration can't be more than {MAX_DURATION_YEARS} years.",
            ),
        ],
    )
    application_deadline = models.DateField()
    statement_char_limit = models.PositiveIntegerField(
        null=True,
        blank=True,
        help_text='Maximum characters allowed for the personal statement',
    )
    entry_requirements = models.TextField(
        blank=True,
    )
    subjects = models.ManyToManyField(
        Subject,
        related_name='programmes',
        blank=True,
    )
    created_at = models.DateTimeField(
        auto_now_add=True,
    )

    class Meta:
        ordering = ['university__name', 'name']
        constraints = [
            models.UniqueConstraint(
                fields=['university', 'name', 'degree_type'],
                name='unique_programme_per_university',
                violation_error_message='This university already has this programme at this degree level.',
            ),
        ]

    def __str__(self):
        return f'{self.name} ({self.get_degree_type_display()}) – {self.university.name}'

    @property
    def is_deadline_passed(self):
        return self.application_deadline < timezone.localdate()