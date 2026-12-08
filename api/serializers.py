from rest_framework import serializers

from applications.models import Application
from universities.models import Subject, Programme, University


class SubjectSerializer(serializers.ModelSerializer):
    class Meta:
        model = Subject
        fields = ('name', 'slug')


class ProgrammeSerializer(serializers.ModelSerializer):
    degree_type_display = serializers.CharField(
        source='get_degree_type_display',
        read_only=True,
    )
    subjects = SubjectSerializer(
        many=True,
        read_only=True,
    )
    is_deadline_passed = serializers.BooleanField(
        read_only=True,
    )

    class Meta:
        model = Programme
        fields = (
            'id',
            'name',
            'degree_type',
            'degree_type_display',
            'duration_years',
            'application_deadline',
            'statement_char_limit',
            'subjects',
            'is_deadline_passed',
        )


class UniversitySerializer(serializers.ModelSerializer):
    programmes = ProgrammeSerializer(
        many=True,
        read_only=True,
    )

    class Meta:
        model = University
        fields = (
            'id',
            'name',
            'country',
            'city',
            'website',
            'description',
            'programmes',
        )


class ApplicationSerializer(serializers.ModelSerializer):
    DUPLICATE_MESSAGE = 'You are already tracking this programme.'
    CLOSED_PROGRAMME_MESSAGE = 'The application deadline for this programme has passed.'
    PROGRAMME_LOCKED_MESSAGE = "You can't change the programme of an existing application."

    programme = serializers.PrimaryKeyRelatedField(
        queryset=Programme.objects.all(),
    )
    programme_name = serializers.CharField(
        source='programme.__str__',
        read_only=True,
    )
    status_display = serializers.CharField(
        source='get_status_display',
        read_only=True,
    )

    class Meta:
        model = Application
        fields = (
            'id',
            'programme',
            'programme_name',
            'status',
            'status_display',
            'notes',
            'created_at',
            'updated_at',
        )
        read_only_fields = ('created_at', 'updated_at')

    def validate(self, attrs):
        programme = attrs.get('programme')

        if self.instance is None and programme is not None and programme.is_deadline_passed:
            raise serializers.ValidationError({'programme': self.CLOSED_PROGRAMME_MESSAGE})

        if self.instance is not None and 'programme' in attrs and attrs['programme'] != self.instance.programme:
            raise serializers.ValidationError({'programme': self.PROGRAMME_LOCKED_MESSAGE})

        user = self.context['request'].user

        if programme is None and self.instance is not None:
            programme = self.instance.programme

        duplicates = Application.objects.filter(student=user, programme=programme)

        if self.instance is not None:
            duplicates = duplicates.exclude(pk=self.instance.pk)

        if duplicates.exists():
            raise serializers.ValidationError(self.DUPLICATE_MESSAGE)

        return attrs