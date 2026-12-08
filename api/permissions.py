from rest_framework.permissions import BasePermission


class IsOwner(BasePermission):
    message = 'You can only access your own applications.'

    def has_object_permission(self, request, view, obj):
        return obj.student == request.user