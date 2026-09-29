from rest_framework import viewsets
from .models import (
    AcademicLevel, AcademicSession, Term, Class, Subject,
    Enrollment, Result, Attendance,
)
from .serializers import (
    AcademicLevelSerializer, AcademicSessionSerializer,
    TermSerializer, ClassSerializer, SubjectSerializer,
    EnrollmentSerializer, ResultSerializer, AttendanceSerializer,
)
from accounts.permissions import IsSchoolAdminOrReadOnly, IsTeacherOrAdminOrReadOnly


class AcademicLevelViewSet(viewsets.ModelViewSet):
    serializer_class = AcademicLevelSerializer
    permission_classes = [IsSchoolAdminOrReadOnly]

    def get_queryset(self):
        user = self.request.user
        if user.role == user.Role.SUPER_ADMIN:
            return AcademicLevel.objects.all()
        return AcademicLevel.objects.filter(school=user.school)
def perform_create(self, serializer):
    from accounts.utils import get_target_school
    serializer.save(school=get_target_school(self.request))

class AcademicSessionViewSet(viewsets.ModelViewSet):
    serializer_class = AcademicSessionSerializer
    permission_classes = [IsSchoolAdminOrReadOnly]

    def get_queryset(self):
        user = self.request.user
        if user.role == user.Role.SUPER_ADMIN:
            return AcademicSession.objects.all()
        return AcademicSession.objects.filter(school=user.school)

    def perform_create(self, serializer):
        from accounts.utils import get_target_school
        serializer.save(school=get_target_school(self.request))

class TermViewSet(viewsets.ModelViewSet):
    serializer_class = TermSerializer
    permission_classes = [IsSchoolAdminOrReadOnly]

    def get_queryset(self):
        user = self.request.user
        if user.role == user.Role.SUPER_ADMIN:
            return Term.objects.all()
        return Term.objects.filter(session__school=user.school)


class ClassViewSet(viewsets.ModelViewSet):
    serializer_class = ClassSerializer
    permission_classes = [IsSchoolAdminOrReadOnly]

    def get_queryset(self):
        user = self.request.user
        if user.role == user.Role.SUPER_ADMIN:
            return Class.objects.all()
        return Class.objects.filter(school=user.school)

    def perform_create(self, serializer):
        from accounts.utils import get_target_school
        serializer.save(school=get_target_school(self.request))

class SubjectViewSet(viewsets.ModelViewSet):
    serializer_class = SubjectSerializer
    permission_classes = [IsSchoolAdminOrReadOnly]

    def get_queryset(self):
        user = self.request.user
        if user.role == user.Role.SUPER_ADMIN:
            return Subject.objects.all()
        return Subject.objects.filter(school=user.school)

    def perform_create(self, serializer):
        from accounts.utils import get_target_school
        serializer.save(school=get_target_school(self.request))

class EnrollmentViewSet(viewsets.ModelViewSet):
    serializer_class = EnrollmentSerializer
    permission_classes = [IsSchoolAdminOrReadOnly]

    def get_queryset(self):
        user = self.request.user
        if user.role == user.Role.SUPER_ADMIN:
            return Enrollment.objects.all()
        return Enrollment.objects.filter(student__school=user.school)


class ResultViewSet(viewsets.ModelViewSet):
    serializer_class = ResultSerializer
    permission_classes = [IsTeacherOrAdminOrReadOnly]

    def get_queryset(self):
        user = self.request.user
        if user.role == user.Role.SUPER_ADMIN:
            return Result.objects.all()
        if user.role == user.Role.STUDENT:
            return Result.objects.filter(student__user=user)
        if user.role == user.Role.PARENT:
            return Result.objects.filter(student__parent=user)
        return Result.objects.filter(student__school=user.school)


class AttendanceViewSet(viewsets.ModelViewSet):
    serializer_class = AttendanceSerializer
    permission_classes = [IsTeacherOrAdminOrReadOnly]

    def get_queryset(self):
        user = self.request.user
        if user.role == user.Role.SUPER_ADMIN:
            return Attendance.objects.all()
        if user.role == user.Role.STUDENT:
            return Attendance.objects.filter(student__user=user)
        if user.role == user.Role.PARENT:
            return Attendance.objects.filter(student__parent=user)
        return Attendance.objects.filter(student__school=user.school)