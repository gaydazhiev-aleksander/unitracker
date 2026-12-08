from datetime import timedelta

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from accounts.signals import STUDENTS_GROUP, MENTORS_GROUP
from applications.models import Application
from universities.forms import ProgrammeForm
from universities.models import University, Programme

UserModel = get_user_model()

TEST_PASSWORD = 'Str0ngPass!2026'


class UniversitiesTests(TestCase):
    def setUp(self):
        self.mentors_group = Group.objects.get(name=MENTORS_GROUP)

        self.student = UserModel.objects.create_user(
            username='student',
            email='student@example.com',
            password=TEST_PASSWORD,
        )
        self.student.groups.add(Group.objects.get(name=STUDENTS_GROUP))

        self.mentor = UserModel.objects.create_user(
            username='mentor',
            email='mentor@example.com',
            password=TEST_PASSWORD,
        )
        self.mentor.groups.add(self.mentors_group)

        self.university = University.objects.create(
            name='University College London',
            country='United Kingdom',
            city='London',
            created_by=self.mentor,
        )
        self.programme = Programme.objects.create(
            university=self.university,
            name='Computer Science',
            degree_type=Programme.DegreeType.BACHELOR,
            duration_years=3,
            application_deadline=timezone.localdate() + timedelta(days=30),
        )

    def test_university_list_is_public(self):
        response = self.client.get(reverse('university-list'))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, self.university.name)

    def test_student_cannot_open_university_create(self):
        self.client.force_login(self.student)

        response = self.client.get(reverse('university-create'))

        self.assertEqual(response.status_code, 403)

    def test_mentor_can_create_university(self):
        self.client.force_login(self.mentor)

        response = self.client.post(
            reverse('university-create'),
            data={
                'name': 'Delft University of Technology',
                'country': 'Netherlands',
                'city': 'Delft',
                'website': 'https://www.tudelft.nl',
                'description': 'Technical university in the Netherlands.',
            },
        )

        created = University.objects.get(name='Delft University of Technology')
        self.assertRedirects(response, created.get_absolute_url())
        self.assertEqual(created.created_by, self.mentor)

    def test_other_mentor_cannot_edit_university(self):
        other_mentor = UserModel.objects.create_user(
            username='othermentor',
            email='othermentor@example.com',
            password=TEST_PASSWORD,
        )
        other_mentor.groups.add(self.mentors_group)
        self.client.force_login(other_mentor)

        response = self.client.get(
            reverse('university-update', kwargs={'pk': self.university.pk}),
        )

        self.assertEqual(response.status_code, 404)

    def test_programme_with_applications_cannot_be_deleted(self):
        Application.objects.create(
            student=self.student,
            programme=self.programme,
        )
        self.client.force_login(self.mentor)

        response = self.client.post(
            reverse('programme-delete', kwargs={'pk': self.programme.pk}),
        )

        self.assertTrue(Programme.objects.filter(pk=self.programme.pk).exists())
        self.assertRedirects(
            response,
            self.university.get_absolute_url(),
            fetch_redirect_response=False,
        )

    def test_programme_form_rejects_duplicate(self):
        form = ProgrammeForm(
            data={
                'name': 'computer science',
                'degree_type': Programme.DegreeType.BACHELOR,
                'duration_years': 3,
                'application_deadline': timezone.localdate() + timedelta(days=60),
            },
            instance=Programme(university=self.university),
        )

        self.assertFalse(form.is_valid())
        self.assertIn(ProgrammeForm.DUPLICATE_MESSAGE, form.non_field_errors())

    def test_university_list_search_filters_results(self):
        other = University.objects.create(
            name='Utrecht University',
            country='Netherlands',
            city='Utrecht',
        )

        response = self.client.get(
            reverse('university-list'),
            data={'q': self.university.name},
        )

        self.assertContains(response, self.university.name)
        self.assertNotContains(response, other.name)

    def test_is_deadline_passed(self):
        past_programme = Programme.objects.create(
            university=self.university,
            name='Economics',
            degree_type=Programme.DegreeType.BACHELOR,
            duration_years=3,
            application_deadline=timezone.localdate() - timedelta(days=1),
        )

        self.assertTrue(past_programme.is_deadline_passed)
        self.assertFalse(self.programme.is_deadline_passed)