import logging
from datetime import timedelta

from celery import shared_task
from django.utils import timezone

from applications.models import Application, Notification
from applications.statement_readers import get_reader, count_text

logger = logging.getLogger(__name__)

REMINDER_DAYS = (7, 3, 1)
MESSAGE_MAX_LENGTH = 255


@shared_task
def analyze_statement(application_id):
    try:
        application = Application.objects.select_related('programme').get(pk=application_id)
    except Application.DoesNotExist:
        logger.info('Application %s no longer exists; skipping statement analysis.', application_id)
        return

    if not application.personal_statement:
        application.statement_char_count = None
        application.statement_word_count = None
        application.statement_checked_at = None
        application.save(update_fields=[
            'statement_char_count',
            'statement_word_count',
            'statement_checked_at',
        ])
        return

    try:
        reader = get_reader(application.personal_statement.name)

        with application.personal_statement.open('rb') as file:
            text = reader.read_text(file)

        char_count, word_count = count_text(text)

        application.statement_char_count = char_count
        application.statement_word_count = word_count
        application.statement_checked_at = timezone.now()
        application.save(update_fields=[
            'statement_char_count',
            'statement_word_count',
            'statement_checked_at',
        ])
    except Exception as error:
        logger.warning(
            'Could not analyse the statement for application %s: %s',
            application_id,
            error,
        )


@shared_task
def send_deadline_reminders():
    today = timezone.localdate()
    created_count = 0
    active_statuses = [Application.Status.PLANNING, Application.Status.IN_PROGRESS]

    for days in REMINDER_DAYS:
        applications = (
            Application.objects
            .filter(
                programme__application_deadline=today + timedelta(days=days),
                status__in=active_statuses,
            )
            .select_related('programme__university')
        )

        for application in applications:
            programme = application.programme
            day_word = 'day' if days == 1 else 'days'
            message = f'{programme.name} at {programme.university.name} is due in {days} {day_word}.'

            _, created = Notification.objects.get_or_create(
                application=application,
                days_before=days,
                defaults={
                    'recipient': application.student,
                    'message': message[:MESSAGE_MAX_LENGTH],
                },
            )

            if created:
                created_count += 1

    return created_count