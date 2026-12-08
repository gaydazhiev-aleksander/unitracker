from datetime import timedelta

from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from common.templatetags.unitracker_tags import days_until
from universities.models import University, Programme


class CommonTests(TestCase):
    def setUp(self):
        self.university = University.objects.create(
            name='University College London',
            country='United Kingdom',
            city='London',
        )
        self.programme = Programme.objects.create(
            university=self.university,
            name='Computer Science',
            degree_type=Programme.DegreeType.BACHELOR,
            duration_years=3,
            application_deadline=timezone.localdate() + timedelta(days=14),
        )

    def test_days_until_filter(self):
        today = timezone.localdate()

        self.assertEqual(days_until(today + timedelta(days=5)), 5)
        self.assertEqual(days_until(today), 0)
        self.assertIsNone(days_until(None))

    def test_home_page_shows_upcoming_programme(self):
        response = self.client.get(reverse('home'))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, self.programme.name)
        self.assertIn(self.programme, response.context['upcoming_programmes'])