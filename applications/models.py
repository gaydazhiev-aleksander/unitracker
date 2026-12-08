from django.conf import settings
from django.core.validators import FileExtensionValidator
from django.db import models
from django.urls import reverse


class Application(models.Model):
    ALLOWED_STATEMENT_EXTENSIONS = ['pdf', 'docx', 'txt']

    class Status(models.TextChoices):
        PLANNING = 'planning', 'Planning'
        IN_PROGRESS = 'in_progress', 'In progress'
        SUBMITTED = 'submitted', 'Submitted'
        OFFER = 'offer', 'Offer received'
        REJECTED = 'rejected', 'Rejected'
        WITHDRAWN = 'withdrawn', 'Withdrawn'

    student = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='applications',
    )
    programme = models.ForeignKey(
        'universities.Programme',
        on_delete=models.PROTECT,
        related_name='applications',
    )
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.PLANNING,
    )
    personal_statement = models.FileField(
        upload_to='statements/',
        blank=True,
        null=True,
        validators=[
            FileExtensionValidator(
                allowed_extensions=ALLOWED_STATEMENT_EXTENSIONS,
                message='Only PDF, DOCX and TXT files are allowed.',
            ),
        ],
    )
    statement_char_count = models.PositiveIntegerField(
        null=True,
        blank=True,
    )
    statement_word_count = models.PositiveIntegerField(
        null=True,
        blank=True,
    )
    statement_checked_at = models.DateTimeField(
        null=True,
        blank=True,
    )
    notes = models.TextField(
        blank=True,
    )
    shared_with = models.ManyToManyField(
        settings.AUTH_USER_MODEL,
        related_name='shared_applications',
        blank=True,
    )
    created_at = models.DateTimeField(
        auto_now_add=True,
    )
    updated_at = models.DateTimeField(
        auto_now=True,
    )

    class Meta:
        ordering = ['programme__application_deadline']
        constraints = [
            models.UniqueConstraint(
                fields=['student', 'programme'],
                name='unique_application_per_programme',
                violation_error_message='You are already tracking this programme.',
            ),
        ]

    def __str__(self):
        return f'{self.student.username} → {self.programme}'

    def get_absolute_url(self):
        return reverse('application-detail', kwargs={'pk': self.pk})

    @property
    def is_statement_over_limit(self):
        limit = self.programme.statement_char_limit

        if self.statement_char_count is None or limit is None:
            return False

        return self.statement_char_count > limit


class Notification(models.Model):
    recipient = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='notifications',
    )
    application = models.ForeignKey(
        Application,
        on_delete=models.CASCADE,
        related_name='notifications',
    )
    days_before = models.PositiveSmallIntegerField()
    message = models.CharField(
        max_length=255,
    )
    is_read = models.BooleanField(
        default=False,
    )
    created_at = models.DateTimeField(
        auto_now_add=True,
    )

    class Meta:
        ordering = ['-created_at']
        constraints = [
            models.UniqueConstraint(
                fields=['application', 'days_before'],
                name='unique_reminder_per_application_and_day',
            ),
        ]

    def __str__(self):
        return self.message