from rest_framework import viewsets
from rest_framework.exceptions import PermissionDenied
from .models import School
from .serializers import SchoolSerializer
from accounts.permissions import IsSchoolAdminOrReadOnly


class SchoolViewSet(viewsets.ModelViewSet):
    serializer_class = SchoolSerializer
    permission_classes = [IsSchoolAdminOrReadOnly]

    def get_queryset(self):
        user = self.request.user
        if user.role == user.Role.SUPER_ADMIN:
            return School.objects.all()
        if user.school:
            return School.objects.filter(id=user.school.id)
        return School.objects.none()

    def perform_create(self, serializer):
        raise PermissionDenied("Creating schools is not allowed via this endpoint.")

    def perform_destroy(self, instance):
        raise PermissionDenied("Deleting schools is not allowed.")

    def perform_update(self, serializer):
        user = self.request.user
        if user.role == user.Role.SUPER_ADMIN:
            serializer.save()
            return
        if user.role == user.Role.SCHOOL_ADMIN and user.school and user.school.id == serializer.instance.id:
            serializer.save()
            return
        raise PermissionDenied("You can only update your own school.")