from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.test import TestCase
from django.urls import reverse

from accounts.forms import ProfileEditForm, RegisterForm
from accounts.models import Profile
from accounts.signals import STUDENTS_GROUP, MENTORS_GROUP

UserModel = get_user_model()

TEST_PASSWORD = 'Str0ngPass!2026'


class AccountsTests(TestCase):
    def setUp(self):
        self.user = UserModel.objects.create_user(
            username='maria',
            email='maria@example.com',
            password=TEST_PASSWORD,
        )

    def test_profile_is_created_automatically(self):
        self.assertTrue(Profile.objects.filter(user=self.user).exists())
        self.assertEqual(self.user.profile.user, self.user)

    def test_register_adds_user_to_students_and_logs_in(self):
        response = self.client.post(
            reverse('register'),
            data={
                'username': 'ivan',
                'email': 'ivan@example.com',
                'password1': TEST_PASSWORD,
                'password2': TEST_PASSWORD,
            },
        )

        self.assertEqual(response.status_code, 302)

        new_user = UserModel.objects.get(username='ivan')
        self.assertTrue(new_user.groups.filter(name=STUDENTS_GROUP).exists())
        self.assertIn('_auth_user_id', self.client.session)
        self.assertEqual(int(self.client.session['_auth_user_id']), new_user.pk)

    def test_register_rejects_email_in_different_case(self):
        UserModel.objects.create_user(
            username='stu',
            email='stu@x.com',
            password=TEST_PASSWORD,
        )
        users_before = UserModel.objects.count()

        response = self.client.post(
            reverse('register'),
            data={
                'username': 'stu2',
                'email': 'STU@x.com',
                'password1': TEST_PASSWORD,
                'password2': TEST_PASSWORD,
            },
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(UserModel.objects.count(), users_before)
        self.assertIn(RegisterForm.DUPLICATE_EMAIL_MESSAGE, response.context['form'].errors['email'])

    def test_profile_page_requires_login(self):
        profile_url = reverse('profile-detail')

        response = self.client.get(profile_url)

        self.assertRedirects(response, f"{reverse('login')}?next={profile_url}")

    def test_profile_form_username_is_read_only(self):
        form = ProfileEditForm(instance=self.user.profile)

        self.assertTrue(form.fields['username'].disabled)
        self.assertEqual(form.fields['username'].initial, 'maria')

    def test_groups_have_distinct_permissions(self):
        mentors = Group.objects.get(name=MENTORS_GROUP)
        students = Group.objects.get(name=STUDENTS_GROUP)

        self.assertTrue(mentors.permissions.filter(codename='add_university').exists())
        self.assertFalse(students.permissions.filter(codename='add_university').exists())