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


class AcademicLevelViewSet(viewsets.ModelViewSet):
    serializer_class = AcademicLevelSerializer

    def get_queryset(self):
        user = self.request.user
        if user.role == user.Role.SUPER_ADMIN:
            return AcademicLevel.objects.all()
        return AcademicLevel.objects.filter(school=user.school)


class AcademicSessionViewSet(viewsets.ModelViewSet):
    serializer_class = AcademicSessionSerializer

    def get_queryset(self):
        user = self.request.user
        if user.role == user.Role.SUPER_ADMIN:
            return AcademicSession.objects.all()
        return AcademicSession.objects.filter(school=user.school)


class TermViewSet(viewsets.ModelViewSet):
    serializer_class = TermSerializer

    def get_queryset(self):
        user = self.request.user
        if user.role == user.Role.SUPER_ADMIN:
            return Term.objects.all()
        return Term.objects.filter(session__school=user.school)


class ClassViewSet(viewsets.ModelViewSet):
    serializer_class = ClassSerializer

    def get_queryset(self):
        user = self.request.user
        if user.role == user.Role.SUPER_ADMIN:
            return Class.objects.all()
        return Class.objects.filter(school=user.school)


class SubjectViewSet(viewsets.ModelViewSet):
    serializer_class = SubjectSerializer

    def get_queryset(self):
        user = self.request.user
        if user.role == user.Role.SUPER_ADMIN:
            return Subject.objects.all()
        return Subject.objects.filter(school=user.school)


class EnrollmentViewSet(viewsets.ModelViewSet):
    serializer_class = EnrollmentSerializer

    def get_queryset(self):
        user = self.request.user
        if user.role == user.Role.SUPER_ADMIN:
            return Enrollment.objects.all()
        return Enrollment.objects.filter(student__school=user.school)


class ResultViewSet(viewsets.ModelViewSet):
    serializer_class = ResultSerializer

    def get_queryset(self):
        user = self.request.user
        if user.role == user.Role.SUPER_ADMIN:
            return Result.objects.all()
        return Result.objects.filter(student__school=user.school)


class AttendanceViewSet(viewsets.ModelViewSet):
    serializer_class = AttendanceSerializer

    def get_queryset(self):
        user = self.request.user
        if user.role == user.Role.SUPER_ADMIN:
            return Attendance.objects.all()
        return Attendance.objects.filter(student__school=user.school)