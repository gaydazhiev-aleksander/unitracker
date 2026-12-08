from django.conf import settings
from django.contrib import admin
from django.urls import path, include, re_path
from django.views.static import serve

urlpatterns = [
    path('admin/', admin.site.urls),
    path('accounts/', include('accounts.urls')),
    path('universities/', include('universities.urls')),
    path('applications/', include('applications.urls')),
    path('api/', include('api.urls')),
    path('', include('common.urls')),
]

urlpatterns += [
    re_path(
        r'^media/(?P<path>(?:avatars|universities)/(?!.*\.\.).*)$',
        serve,
        {'document_root': settings.MEDIA_ROOT},
    ),
]