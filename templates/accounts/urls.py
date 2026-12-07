from django.contrib.auth.views import LoginView, LogoutView
from django.urls import path

from accounts.forms import LoginForm
from accounts.views import RegisterView, ProfileDetailView, ProfileEditView

urlpatterns = [
    path('register/', RegisterView.as_view(), name='register'),
    path(
        'login/',
        LoginView.as_view(
            template_name='accounts/login.html',
            redirect_authenticated_user=True,
            authentication_form=LoginForm,
        ),
        name='login',
    ),
    path('logout/', LogoutView.as_view(), name='logout'),
    path('profile/', ProfileDetailView.as_view(), name='profile-detail'),
    path('profile/edit/', ProfileEditView.as_view(), name='profile-edit'),
]