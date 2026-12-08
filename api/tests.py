import json
from datetime import timedelta

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from api.serializers import ApplicationSerializer
from applications.models import Application
from universities.models import University, Programme

UserModel = get_user_model()

TEST_PASSWORD = 'Str0ngPass!2026'


class ApiTests(TestCase):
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
            application_deadline=timezone.localdate() + timedelta(days=30),
        )

        self.owner = UserModel.objects.create_user(
            username='owner',
            email='owner@example.com',
            password=TEST_PASSWORD,
        )
        self.stranger = UserModel.objects.create_user(
            username='stranger',
            email='stranger@example.com',
            password=TEST_PASSWORD,
        )

        self.application = Application.objects.create(
            student=self.owner,
            programme=self.programme,
        )

    def test_universities_endpoint_is_public(self):
        response = self.client.get(reverse('api-university-list'))

        self.assertEqual(response.status_code, 200)

    def test_applications_endpoint_requires_login(self):
        response = self.client.get(reverse('api-application-list'))

        self.assertEqual(response.status_code, 403)

    def test_api_lists_only_own_applications(self):
        url = reverse('api-application-list')

        self.client.force_login(self.stranger)
        stranger_response = self.client.get(url)

        self.client.force_login(self.owner)
        owner_response = self.client.get(url)

        self.assertEqual(stranger_response.json()['count'], 0)
        self.assertEqual(owner_response.json()['count'], 1)

    def test_api_rejects_closed_programme(self):
        closed_programme = Programme.objects.create(
            university=self.university,
            name='Economics',
            degree_type=Programme.DegreeType.BACHELOR,
            duration_years=3,
            application_deadline=timezone.localdate() - timedelta(days=1),
        )
        self.client.force_login(self.stranger)

        response = self.client.post(
            reverse('api-application-list'),
            data={
                'programme': closed_programme.pk,
                'status': Application.Status.PLANNING,
            },
            content_type='application/json',
        )

        self.assertEqual(response.status_code, 400)
        self.assertIn(ApplicationSerializer.CLOSED_PROGRAMME_MESSAGE, response.json()['programme'])
        self.assertFalse(Application.objects.filter(programme=closed_programme).exists())

    def test_api_cannot_change_programme_of_application(self):
        other_programme = Programme.objects.create(
            university=self.university,
            name='Mathematics',
            degree_type=Programme.DegreeType.BACHELOR,
            duration_years=3,
            application_deadline=timezone.localdate() + timedelta(days=30),
        )
        self.client.force_login(self.owner)

        response = self.client.patch(
            reverse('api-application-detail', kwargs={'pk': self.application.pk}),
            data=json.dumps({'programme': other_programme.pk}),
            content_type='application/json',
        )

        self.assertEqual(response.status_code, 400)
        self.assertIn(ApplicationSerializer.PROGRAMME_LOCKED_MESSAGE, response.json()['programme'])

        self.application.refresh_from_db()
        self.assertEqual(self.application.programme, self.programme)