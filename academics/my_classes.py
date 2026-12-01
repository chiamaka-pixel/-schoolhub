from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.exceptions import PermissionDenied
from rest_framework.permissions import IsAuthenticated

from .models import Enrollment, Term, TimetableEntry


def full_name(user):
    return user.get_full_name() or user.username


class MyClassesView(APIView):
    """The classes, subjects and students that the logged-in teacher teaches."""
    permission_classes = [IsAuthenticated]

    def get(self, request):
        user = request.user
        if user.role != user.Role.TEACHER:
            raise PermissionDenied('Only teachers have a My classes list.')

        teacher = getattr(user, 'teacher_profile', None)
        entries = []
        if teacher is not None:
            entries = TimetableEntry.objects.filter(
                teacher=teacher, class_assigned__school=user.school
            ).select_related('class_assigned', 'subject')

        classes = {}
        subjects = {}
        for e in entries:
            c = classes.setdefault(e.class_assigned_id, {
                'id': e.class_assigned_id,
                'name': e.class_assigned.name,
                'subjects': {},
                'student_count': 0,
            })
            c['subjects'][e.subject_id] = {
                'id': e.subject_id, 'name': e.subject.name, 'code': e.subject.code,
            }
            s = subjects.setdefault(e.subject_id, {
                'id': e.subject_id, 'name': e.subject.name, 'code': e.subject.code,
                'classes': {},
            })
            s['classes'][e.class_assigned_id] = {
                'id': e.class_assigned_id, 'name': e.class_assigned.name,
            }

        term = Term.objects.filter(session__school=user.school, is_active=True).first()
        students = []
        if term and classes:
            enrollments = Enrollment.objects.filter(
                class_assigned_id__in=list(classes.keys()), term=term
            ).select_related('student__user', 'class_assigned')
            for en in enrollments:
                students.append({
                    'id': en.student.id,
                    'name': full_name(en.student.user),
                    'status': en.student.status,
                    'class_id': en.class_assigned_id,
                    'class_name': en.class_assigned.name,
                })
                classes[en.class_assigned_id]['student_count'] += 1

        class_list = []
        for c in classes.values():
            c['subjects'] = sorted(c['subjects'].values(), key=lambda x: x['name'])
            class_list.append(c)
        class_list.sort(key=lambda x: x['name'])

        subject_list = []
        for s in subjects.values():
            s['classes'] = sorted(s['classes'].values(), key=lambda x: x['name'])
            subject_list.append(s)
        subject_list.sort(key=lambda x: x['name'])

        students.sort(key=lambda x: (x['class_name'], x['name']))

        return Response({
            'term': {'id': term.id, 'name': term.name} if term else None,
            'classes': class_list,
            'subjects': subject_list,
            'students': students,
        })