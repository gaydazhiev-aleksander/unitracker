from django.apps import apps
from django.conf import settings
from django.contrib.auth.management import create_permissions
from django.contrib.auth.models import Group, Permission
from django.db.models.signals import post_save
from django.dispatch import receiver

from accounts.models import Profile

STUDENTS_GROUP = 'Students'
MENTORS_GROUP = 'Mentors'


@receiver(post_save, sender=settings.AUTH_USER_MODEL)
def create_profile(sender, instance, created, **kwargs):
    if created:
        Profile.objects.create(user=instance)


def create_groups(sender, **kwargs):
    create_permissions(apps.get_app_config('universities'), verbosity=0)
    create_permissions(apps.get_app_config('applications'), verbosity=0)

    students, _ = Group.objects.get_or_create(name=STUDENTS_GROUP)
    mentors, _ = Group.objects.get_or_create(name=MENTORS_GROUP)

    university_permissions = Permission.objects.filter(
        content_type__app_label='universities',
    )
    application_permissions = Permission.objects.filter(
        content_type__app_label='applications',
    )

    mentors.permissions.set(
        university_permissions
        | application_permissions.filter(codename='view_application'),
    )
    students.permissions.set(
        university_permissions.filter(codename__startswith='view_')
        | application_permissions,
    )