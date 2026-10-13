from rest_framework import viewsets, status
from rest_framework.views import APIView
from rest_framework.response import Response
from .models import Teacher
from .serializers import TeacherSerializer, TeacherCreateSerializer
from accounts.permissions import IsSchoolAdminOrReadOnly
from accounts.utils import get_target_school


class TeacherViewSet(viewsets.ModelViewSet):
    serializer_class = TeacherSerializer
    permission_classes = [IsSchoolAdminOrReadOnly]

    # No 'post': teachers are created only through /api/create-teacher/,
    # which sets the school and the login user safely.
    http_method_names = ['get', 'put', 'patch', 'delete', 'head', 'options']

    def get_queryset(self):
        user = self.request.user
        if user.role == user.Role.SUPER_ADMIN:
            return Teacher.objects.all()
        return Teacher.objects.filter(school=user.school)


class CreateTeacherView(APIView):
    permission_classes = [IsSchoolAdminOrReadOnly]

    def post(self, request):
        school = get_target_school(request)
        serializer = TeacherCreateSerializer(
            data=request.data,
            context={'school': school},
        )
        serializer.is_valid(raise_exception=True)
        teacher = serializer.save()
        return Response(
            TeacherSerializer(teacher).data,
            status=status.HTTP_201_CREATED,
        )