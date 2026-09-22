from django.contrib import admin
from django.urls import path, include
from rest_framework.routers import DefaultRouter
from rest_framework.authtoken.views import obtain_auth_token
from schools.views import SchoolViewSet
from academics.views import (
    AcademicLevelViewSet, AcademicSessionViewSet,
    TermViewSet, ClassViewSet, SubjectViewSet,
    EnrollmentViewSet, ResultViewSet, AttendanceViewSet,
)
from students.views import StudentViewSet
from staff.views import TeacherViewSet

router = DefaultRouter()
router.register('schools', SchoolViewSet)
router.register('levels', AcademicLevelViewSet)
router.register('sessions', AcademicSessionViewSet)
router.register('terms', TermViewSet)
router.register('classes', ClassViewSet)
router.register('subjects', SubjectViewSet)
router.register('enrollments', EnrollmentViewSet)
router.register('results', ResultViewSet)
router.register('attendance', AttendanceViewSet)
router.register('students', StudentViewSet, basename='student')
router.register('teachers', TeacherViewSet)

urlpatterns = [
    path('admin/', admin.site.urls),
    path('api/', include(router.urls)),
    path('api/login/', obtain_auth_token),
]