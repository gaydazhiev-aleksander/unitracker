import shutil
import tempfile
from datetime import timedelta

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.core.files.base import ContentFile
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils import timezone

from accounts.signals import STUDENTS_GROUP, MENTORS_GROUP
from applications.forms import ApplicationForm
from applications.models import Application, Notification
from applications.tasks import send_deadline_reminders
from universities.models import University, Programme

UserModel = get_user_model()

TEST_PASSWORD = 'Str0ngPass!2026'
TEST_MEDIA = tempfile.mkdtemp()


@override_settings(MEDIA_ROOT=TEST_MEDIA)
class ApplicationsTests(TestCase):
    @classmethod
    def tearDownClass(cls):
        super().tearDownClass()
        shutil.rmtree(TEST_MEDIA, ignore_errors=True)

    def setUp(self):
        students_group = Group.objects.get(name=STUDENTS_GROUP)
        mentors_group = Group.objects.get(name=MENTORS_GROUP)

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
            application_deadline=timezone.localdate() + timedelta(days=3),
            statement_char_limit=10,
        )

        self.owner = UserModel.objects.create_user(
            username='owner',
            email='owner@example.com',
            password=TEST_PASSWORD,
        )
        self.owner.groups.add(students_group)

        self.stranger = UserModel.objects.create_user(
            username='stranger',
            email='stranger@example.com',
            password=TEST_PASSWORD,
        )
        self.stranger.groups.add(students_group)

        self.mentor = UserModel.objects.create_user(
            username='mentor',
            email='mentor@example.com',
            password=TEST_PASSWORD,
        )
        self.mentor.groups.add(mentors_group)

        self.application = Application.objects.create(
            student=self.owner,
            programme=self.programme,
        )
        self.application.shared_with.add(self.mentor)

    def test_list_shows_only_own_applications(self):
        self.client.force_login(self.stranger)

        response = self.client.get(reverse('application-list'))

        self.assertEqual(response.status_code, 200)
        self.assertNotContains(response, self.programme.name)

    def test_stranger_gets_404_on_detail(self):
        self.client.force_login(self.stranger)

        response = self.client.get(
            reverse('application-detail', kwargs={'pk': self.application.pk}),
        )

        self.assertEqual(response.status_code, 404)

    def test_shared_mentor_can_view_but_not_edit(self):
        self.client.force_login(self.mentor)

        detail_response = self.client.get(
            reverse('application-detail', kwargs={'pk': self.application.pk}),
        )
        update_response = self.client.get(
            reverse('application-update', kwargs={'pk': self.application.pk}),
        )

        self.assertEqual(detail_response.status_code, 200)
        self.assertEqual(update_response.status_code, 404)

    def test_form_rejects_too_large_statement(self):
        max_bytes = ApplicationForm.MAX_STATEMENT_SIZE_MB * 1024 * 1024
        big_file = SimpleUploadedFile('big.txt', b'x' * (max_bytes + 1))

        form = ApplicationForm(
            data={
                'programme': self.programme.pk,
                'status': Application.Status.PLANNING,
            },
            files={'personal_statement': big_file},
            instance=Application(student=self.owner),
        )

        self.assertFalse(form.is_valid())
        self.assertIn('personal_statement', form.errors)

    def test_upload_triggers_statement_analysis(self):
        self.client.force_login(self.owner)
        statement = SimpleUploadedFile('statement.txt', b'hello world')

        with self.captureOnCommitCallbacks(execute=True):
            response = self.client.post(
                reverse('application-update', kwargs={'pk': self.application.pk}),
                data={
                    'status': Application.Status.IN_PROGRESS,
                    'notes': '',
                    'shared_with': [self.mentor.pk],
                    'personal_statement': statement,
                },
            )

        self.assertEqual(response.status_code, 302)

        self.application.refresh_from_db()
        self.assertEqual(self.application.statement_char_count, 11)
        self.assertEqual(self.application.statement_word_count, 2)
        self.assertIsNotNone(self.application.statement_checked_at)
        self.assertTrue(self.application.is_statement_over_limit)

    def test_reminders_are_created_once(self):
        self.assertEqual(send_deadline_reminders(), 1)
        self.assertEqual(send_deadline_reminders(), 0)
        self.assertEqual(Notification.objects.count(), 1)

    def test_stranger_cannot_download_statement(self):
        self.application.personal_statement.save(
            'statement.txt',
            ContentFile(b'my personal statement'),
        )
        self.client.force_login(self.stranger)

        response = self.client.get(
            reverse('application-statement', kwargs={'pk': self.application.pk}),
        )

        self.assertEqual(response.status_code, 404)