from rest_framework import viewsets, status
from rest_framework.views import APIView
from rest_framework.response import Response
from .models import Student
from .serializers import StudentSerializer, StudentCreateSerializer, ParentCreateSerializer
from accounts.permissions import IsSchoolAdminOrReadOnly
from accounts.utils import get_target_school


class StudentViewSet(viewsets.ModelViewSet):
    serializer_class = StudentSerializer
    permission_classes = [IsSchoolAdminOrReadOnly]

    # No 'post': students are created only through /api/create-student/,
    # which sets the school and the login user safely.
    http_method_names = ['get', 'put', 'patch', 'delete', 'head', 'options']

    def get_queryset(self):
        user = self.request.user
        if user.role == user.Role.SUPER_ADMIN:
            return Student.objects.all()
        if user.role == user.Role.PARENT:
            return Student.objects.filter(parent=user)
        if user.role == user.Role.STUDENT:
            return Student.objects.filter(user=user)
        return Student.objects.filter(school=user.school)


class CreateStudentView(APIView):
    permission_classes = [IsSchoolAdminOrReadOnly]

    def post(self, request):
        school = get_target_school(request)
        serializer = StudentCreateSerializer(
            data=request.data,
            context={'school': school},
        )
        serializer.is_valid(raise_exception=True)
        student = serializer.save()
        return Response(
            StudentSerializer(student).data,
            status=status.HTTP_201_CREATED,
        )


class CreateParentView(APIView):
    permission_classes = [IsSchoolAdminOrReadOnly]

    def post(self, request):
        school = get_target_school(request)
        serializer = ParentCreateSerializer(
            data=request.data,
            context={'school': school},
        )
        serializer.is_valid(raise_exception=True)
        parent_user = serializer.save()
        return Response({
            'id': parent_user.id,
            'username': parent_user.username,
            'message': 'Parent account created and linked.',
        }, status=status.HTTP_201_CREATED)