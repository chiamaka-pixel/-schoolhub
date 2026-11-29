from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.exceptions import PermissionDenied, NotFound
from rest_framework.permissions import IsAuthenticated

from .models import Class, Term, Enrollment, TimetableEntry
from .teacher_scope import teaches_class


def full_name(user):
    return user.get_full_name() or user.username


class ClassOverviewView(APIView):
    """One class: its students for the active term, and its subjects with teachers."""
    permission_classes = [IsAuthenticated]

    def get(self, request, pk):
        user = request.user
        allowed = (user.Role.SUPER_ADMIN, user.Role.SCHOOL_ADMIN, user.Role.TEACHER)
        if user.role not in allowed:
            raise PermissionDenied('Only admins and teachers can open a class.')

        # Super admin can open any class; everyone else only their own school's classes
        if user.role == user.Role.SUPER_ADMIN:
            classes = Class.objects.all()
        else:
            classes = Class.objects.filter(school=user.school)

        class_obj = classes.filter(pk=pk).first()
        if class_obj is None:
            raise NotFound('Class not found.')
        if user.role == user.Role.TEACHER and not teaches_class(user, class_obj):
            raise PermissionDenied('You do not teach in this class.')

        term = Term.objects.filter(
            session__school=class_obj.school, is_active=True
        ).select_related('session').first()

        students = []
        if term:
            enrollments = Enrollment.objects.filter(
                class_assigned=class_obj, term=term
            ).select_related('student__user')
            students = [
                {
                    'id': e.student.id,
                    'name': full_name(e.student.user),
                    'status': e.student.status,
                }
                for e in enrollments
            ]

        subjects = {}
        entries = TimetableEntry.objects.filter(
            class_assigned=class_obj
        ).select_related('subject', 'teacher__user')
        for entry in entries:
            item = subjects.setdefault(entry.subject.id, {
                'id': entry.subject.id,
                'name': entry.subject.name,
                'code': entry.subject.code,
                'teachers': [],
            })
            if entry.teacher:
                teacher_name = full_name(entry.teacher.user)
                if teacher_name not in item['teachers']:
                    item['teachers'].append(teacher_name)

        return Response({
            'id': class_obj.id,
            'name': class_obj.name,
            'term': {'id': term.id, 'name': term.name, 'session': term.session.name} if term else None,
            'students': students,
            'subjects': list(subjects.values()),
        })