from django.conf import settings
from django.contrib.auth.models import AbstractUser
from django.core.validators import MinValueValidator, MaxValueValidator
from django.db import models


class AppUser(AbstractUser):
    email = models.EmailField(
        unique=True,
        error_messages={
            'unique': 'An account with this email already exists.',
        },
    )

    class Meta:
        verbose_name = 'user'
        verbose_name_plural = 'users'

    def __str__(self):
        return self.username


class Profile(models.Model):
    MIN_GRADUATION_YEAR = 2020
    MAX_GRADUATION_YEAR = 2035

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='profile',
    )
    school = models.CharField(
        max_length=100,
        blank=True,
    )
    graduation_year = models.PositiveSmallIntegerField(
        null=True,
        blank=True,
        validators=[
            MinValueValidator(
                MIN_GRADUATION_YEAR,
                message=f"Graduation year can't be earlier than {MIN_GRADUATION_YEAR}.",
            ),
            MaxValueValidator(
                MAX_GRADUATION_YEAR,
                message=f"Graduation year can't be later than {MAX_GRADUATION_YEAR}.",
            ),
        ],
    )
    target_countries = models.CharField(
        max_length=200,
        blank=True,
        help_text='e.g. UK, Netherlands',
    )
    bio = models.TextField(
        max_length=500,
        blank=True,
    )
    avatar = models.ImageField(
        upload_to='avatars/',
        blank=True,
        null=True,
    )

    def __str__(self):
        return f'Profile of {self.user.username}'