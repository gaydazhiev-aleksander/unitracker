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