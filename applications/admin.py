from django.contrib import admin

from applications.models import Application, Notification


@admin.register(Application)
class ApplicationAdmin(admin.ModelAdmin):
    list_display = ('student', 'programme', 'status', 'updated_at')
    list_filter = ('status',)
    search_fields = ('student__username', 'programme__name', 'programme__university__name')
    filter_horizontal = ('shared_with',)


@admin.register(Notification)
class NotificationAdmin(admin.ModelAdmin):
    list_display = ('recipient', 'message', 'is_read', 'created_at')
    list_filter = ('is_read',)