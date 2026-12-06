from django.contrib import admin

from universities.models import Subject, University, Programme


@admin.register(Subject)
class SubjectAdmin(admin.ModelAdmin):
    list_display = ('name', 'slug')
    search_fields = ('name',)
    prepopulated_fields = {'slug': ('name',)}


class ProgrammeInline(admin.TabularInline):
    model = Programme
    extra = 0
    fields = ('name', 'degree_type', 'duration_years', 'application_deadline')


@admin.register(University)
class UniversityAdmin(admin.ModelAdmin):
    list_display = ('name', 'country', 'city', 'created_by')
    list_filter = ('country',)
    search_fields = ('name', 'city')
    inlines = [ProgrammeInline]


@admin.register(Programme)
class ProgrammeAdmin(admin.ModelAdmin):
    list_display = ('name', 'university', 'degree_type', 'application_deadline')
    list_filter = ('degree_type', 'university')
    search_fields = ('name', 'university__name')
    filter_horizontal = ('subjects',)