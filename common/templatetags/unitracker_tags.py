from django import template
from django.utils import timezone

register = template.Library()


@register.filter
def days_until(value):
    if not value:
        return None

    today = timezone.localdate()
    return (value - today).days