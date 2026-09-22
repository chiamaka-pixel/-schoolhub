from rest_framework.permissions import BasePermission, SAFE_METHODS


class IsSchoolAdminOrReadOnly(BasePermission):
    def has_permission(self, request, view):
        if request.method in SAFE_METHODS:
            return True
        user = request.user
        return user.is_authenticated and user.role in [
            user.Role.SUPER_ADMIN,
            user.Role.SCHOOL_ADMIN,
        ]


class IsTeacherOrAdminOrReadOnly(BasePermission):
    def has_permission(self, request, view):
        if request.method in SAFE_METHODS:
            return True
        user = request.user
        return user.is_authenticated and user.role in [
            user.Role.SUPER_ADMIN,
            user.Role.SCHOOL_ADMIN,
            user.Role.TEACHER,
        ]