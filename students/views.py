from rest_framework import viewsets, status
from rest_framework.views import APIView
from rest_framework.response import Response
from .models import Student
from .serializers import StudentSerializer, StudentCreateSerializer
from accounts.permissions import IsSchoolAdminOrReadOnly


class StudentViewSet(viewsets.ModelViewSet):
    serializer_class = StudentSerializer
    permission_classes = [IsSchoolAdminOrReadOnly]

    def get_queryset(self):
        user = self.request.user
        if user.role == user.Role.SUPER_ADMIN:
            return Student.objects.all()
        return Student.objects.filter(school=user.school)


class CreateStudentView(APIView):
    permission_classes = [IsSchoolAdminOrReadOnly]

    def post(self, request):
        serializer = StudentCreateSerializer(
            data=request.data,
            context={'school': request.user.school},
        )
        serializer.is_valid(raise_exception=True)
        student = serializer.save()
        return Response(
            StudentSerializer(student).data,
            status=status.HTTP_201_CREATED,
        )