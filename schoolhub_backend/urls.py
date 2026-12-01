from academics.class_overview import ClassOverviewView
from academics.class_attendance import ClassAttendanceSaveView
from academics.class_results import ClassResultsView
from academics.class_report_cards import ClassReportCardsView
from academics.teaching import TeachingEndView, TeachingStartView, TeachingTodayView
from accounts.notifications import NotificationListView, NotificationReadAllView, NotificationReadView
from accounts.views import LockoutAwareLoginView
from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import path, include
from rest_framework.routers import DefaultRouter
from rest_framework.authtoken.views import obtain_auth_token

from accounts.views import RegisterSchoolView, CurrentUserView
from announcements.views import AnnouncementViewSet
from schools.views import SchoolViewSet
from academics.views import (
    AcademicLevelViewSet, AcademicSessionViewSet,
    TermViewSet, ClassViewSet, SubjectViewSet,
    EnrollmentViewSet, ResultViewSet, AttendanceViewSet,
    TimetableEntryViewSet,
    FeeTypeViewSet, FeeStructureViewSet, StudentDiscountViewSet,
    InvoiceViewSet, InvoiceLineItemViewSet, PaymentViewSet,
)
from students.views import StudentViewSet, CreateStudentView, CreateParentView
from staff.views import TeacherViewSet, CreateTeacherView

router = DefaultRouter()
router.register('schools', SchoolViewSet, basename='school')
router.register('levels', AcademicLevelViewSet, basename='academiclevel')
router.register('sessions', AcademicSessionViewSet, basename='academicsession')
router.register('terms', TermViewSet, basename='term')
router.register('classes', ClassViewSet, basename='class')
router.register('subjects', SubjectViewSet, basename='subject')
router.register('enrollments', EnrollmentViewSet, basename='enrollment')
router.register('results', ResultViewSet, basename='result')
router.register('attendance', AttendanceViewSet, basename='attendance')
router.register('students', StudentViewSet, basename='student')
router.register('announcements', AnnouncementViewSet, basename='announcement')
router.register('teachers', TeacherViewSet, basename='teacher')
router.register('timetable', TimetableEntryViewSet, basename='timetableentry')
router.register('feetypes', FeeTypeViewSet, basename='feetype')
router.register('feestructures', FeeStructureViewSet, basename='feestructure')
router.register('studentdiscounts', StudentDiscountViewSet, basename='studentdiscount')
router.register('invoices', InvoiceViewSet, basename='invoice')
router.register('invoicelineitems', InvoiceLineItemViewSet, basename='invoicelineitem')
router.register('payments', PaymentViewSet, basename='payment')

from academics.my_classes import MyClassesView

urlpatterns = [
    path('admin/', admin.site.urls),
    path('api/', include(router.urls)),
    path('api/login/', LockoutAwareLoginView.as_view()),
    path('api/register-school/', RegisterSchoolView.as_view()),
    path('api/create-student/', CreateStudentView.as_view()),
    path('api/create-teacher/', CreateTeacherView.as_view()),
    path('api/create-parent/', CreateParentView.as_view()),
    path('api/me/', CurrentUserView.as_view()),
    path('api/password_reset/', include('django_rest_passwordreset.urls', namespace='password_reset')),
    path('api/classes/<int:pk>/overview/', ClassOverviewView.as_view()),
    path('api/classes/<int:pk>/attendance/', ClassAttendanceSaveView.as_view()),
    path('api/classes/<int:pk>/results/', ClassResultsView.as_view()),
    path('api/classes/<int:pk>/report-cards/', ClassReportCardsView.as_view()),
    path('api/teaching/my-classes/', MyClassesView.as_view(), name='teaching-my-classes'),
    path('api/teaching/today/', TeachingTodayView.as_view()),
    path('api/teaching/start/', TeachingStartView.as_view()),
    path('api/teaching/<int:pk>/end/', TeachingEndView.as_view()),
    path('api/notifications/', NotificationListView.as_view()),
    path('api/notifications/read-all/', NotificationReadAllView.as_view()),
    path('api/notifications/<int:pk>/read/', NotificationReadView.as_view()),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)