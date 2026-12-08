from django import template
from django.utils import timezone

register = template.Library()


@register.filter
def days_until(value):
    if not value:
        return None

    today = timezone.localdate()
    return (value - today).days


@register.filter
def has_group(user, group_name):
    if not user.is_authenticated:
        return False

    return user.groups.filter(name=group_name).exists()


@register.filter
def file_exists(field_file):
    if not field_file:
        return False

    return field_file.storage.exists(field_file.name)