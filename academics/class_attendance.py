from datetime import timedelta

from django.db import transaction
from django.utils import timezone
from django.utils.dateparse import parse_date
from rest_framework.exceptions import NotFound, PermissionDenied
from rest_framework.exceptions import ValidationError as DRFValidationError
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import Attendance, Class, Enrollment, Term
from .teacher_scope import teaches_class
from accounts.notifications import notify
from students.models import Student


class ClassAttendanceSaveView(APIView):
    """Save attendance for one class on one date.

    Body: {"date": "2026-11-09", "records": [{"student": 4, "status": "present"}, ...]}
    Creates a record for each student, or updates it if one already exists that day.
    """
    permission_classes = [IsAuthenticated]

    @transaction.atomic
    def post(self, request, pk):
        user = request.user
        allowed_roles = (user.Role.SUPER_ADMIN, user.Role.SCHOOL_ADMIN, user.Role.TEACHER)
        if user.role not in allowed_roles:
            raise PermissionDenied('Only admins and teachers can take attendance.')

        # Super admin can use any class; everyone else only their own school's classes
        if user.role == user.Role.SUPER_ADMIN:
            classes = Class.objects.all()
        else:
            classes = Class.objects.filter(school=user.school)
        class_obj = classes.filter(pk=pk).first()
        if class_obj is None:
            raise NotFound('Class not found.')
        if user.role == user.Role.TEACHER and not teaches_class(user, class_obj):
            raise PermissionDenied('You do not teach in this class.')

        # Date
        date_text = request.data.get('date')
        try:
            date = parse_date(date_text) if isinstance(date_text, str) else None
        except ValueError:
            date = None
        if date is None:
            raise DRFValidationError({'date': 'Use the format YYYY-MM-DD.'})
        if date > timezone.localdate() + timedelta(days=1):
            raise DRFValidationError({'date': 'You cannot take attendance for a future date.'})

        # Records
        records = request.data.get('records')
        if not isinstance(records, list) or len(records) == 0:
            raise DRFValidationError({'records': 'Send a list of students and statuses.'})

        # Only students enrolled in this class in the active term can be marked
        term = Term.objects.filter(session__school=class_obj.school, is_active=True).first()
        if term is None:
            raise DRFValidationError({'detail': 'There is no active term. Ask your admin to set one.'})
        enrolled_ids = set(
            Enrollment.objects.filter(class_assigned=class_obj, term=term).values_list('student_id', flat=True)
        )

        valid_statuses = set(Attendance.Status.values)
        cleaned = {}
        for item in records:
            if not isinstance(item, dict):
                raise DRFValidationError({'records': 'Each record needs a student and a status.'})
            student_id = item.get('student')
            status = item.get('status')
            if not isinstance(student_id, int) or student_id not in enrolled_ids:
                raise DRFValidationError({'records': f'Student {student_id} is not in this class.'})
            if status not in valid_statuses:
                raise DRFValidationError({'records': f'Invalid status for student {student_id}.'})
            cleaned[student_id] = status

        before = dict(
            Attendance.objects.filter(student_id__in=list(cleaned.keys()), date=date).values_list('student_id', 'status')
        )
        for student_id, status in cleaned.items():
            Attendance.objects.update_or_create(
                student_id=student_id,
                date=date,
                defaults={'class_assigned': class_obj, 'status': status},
            )

        flagged = [sid for sid, st in cleaned.items() if st in ('absent', 'late') and before.get(sid) != st]
        if flagged:
            for student in Student.objects.filter(id__in=flagged).select_related('user', 'parent'):
                name = student.user.get_full_name() or student.user.username
                notify(
                    student.parent,
                    f'{name} was marked {cleaned[student.id]}',
                    f'Attendance for {date} in {class_obj.name}.',
                    '/dashboard',
                )
        return Response({'saved': len(cleaned), 'date': str(date)})