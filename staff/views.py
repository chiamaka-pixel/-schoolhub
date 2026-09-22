from rest_framework import viewsets
from .models import Teacher
from .serializers import TeacherSerializer
from accounts.permissions import IsSchoolAdminOrReadOnly


class TeacherViewSet(viewsets.ModelViewSet):
    serializer_class = TeacherSerializer
    permission_classes = [IsSchoolAdminOrReadOnly]

    def get_queryset(self):
        user = self.request.user
        if user.role == user.Role.SUPER_ADMIN:
            return Teacher.objects.all()
        return Teacher.objects.filter(school=user.school)