from rest_framework import viewsets
from .models import Student
from .serializers import StudentSerializer
from accounts.permissions import IsSchoolAdminOrReadOnly


class StudentViewSet(viewsets.ModelViewSet):
    serializer_class = StudentSerializer
    permission_classes = [IsSchoolAdminOrReadOnly]

    def get_queryset(self):
        user = self.request.user
        if user.role == user.Role.SUPER_ADMIN:
            return Student.objects.all()
        return Student.objects.filter(school=user.school)