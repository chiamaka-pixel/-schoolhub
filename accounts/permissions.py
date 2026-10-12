from rest_framework.permissions import BasePermission, SAFE_METHODS


class IsSchoolAdminOrReadOnly(BasePermission):
    def has_permission(self, request, view):
        user = request.user
        if not user or not user.is_authenticated:
            return False
        if request.method in SAFE_METHODS:
            return True
        return user.role in [
            user.Role.SUPER_ADMIN,
            user.Role.SCHOOL_ADMIN,
        ]


class IsTeacherOrAdminOrReadOnly(BasePermission):
    def has_permission(self, request, view):
        user = request.user
        if not user or not user.is_authenticated:
            return False
        if request.method in SAFE_METHODS:
            return True
        return user.role in [
            user.Role.SUPER_ADMIN,
            user.Role.SCHOOL_ADMIN,
            user.Role.TEACHER,
        ]