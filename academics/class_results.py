from decimal import Decimal, InvalidOperation

from django.db import transaction
from rest_framework.exceptions import NotFound, PermissionDenied
from rest_framework.exceptions import ValidationError as DRFValidationError
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import Class, Enrollment, Result, Subject, Term

CA_MAX = Decimal('40')
EXAM_MAX = Decimal('60')


def full_name(user):
    return user.get_full_name() or user.username


def allowed_subjects(user, class_obj):
    """Subjects this person may enter scores for in this class."""
    if user.role in (user.Role.SUPER_ADMIN, user.Role.SCHOOL_ADMIN):
        return Subject.objects.filter(school=class_obj.school).order_by('name')
    teacher = getattr(user, 'teacher_profile', None)
    if teacher is None:
        return Subject.objects.none()
    return (
        Subject.objects.filter(
            timetable_entries__class_assigned=class_obj,
            timetable_entries__teacher=teacher,
        )
        .distinct()
        .order_by('name')
    )


def to_score(value, label, maximum):
    """Turn a value into a score between 0 and the maximum, with 2 decimals."""
    if value is None or value == '':
        return Decimal('0.00')
    try:
        score = Decimal(str(value)).quantize(Decimal('0.01'))
    except (InvalidOperation, ValueError):
        raise DRFValidationError({'records': f'{label} must be a number.'})
    if not score.is_finite() or score < 0 or score > maximum:
        raise DRFValidationError({'records': f'{label} must be between 0 and {maximum}.'})
    return score


class ClassResultsView(APIView):
    """List or save one subject's scores for one class, in the active term."""
    permission_classes = [IsAuthenticated]

    def _setup(self, request, pk):
        user = request.user
        allowed_roles = (user.Role.SUPER_ADMIN, user.Role.SCHOOL_ADMIN, user.Role.TEACHER)
        if user.role not in allowed_roles:
            raise PermissionDenied('Only admins and teachers can enter results.')

        if user.role == user.Role.SUPER_ADMIN:
            classes = Class.objects.all()
        else:
            classes = Class.objects.filter(school=user.school)
        class_obj = classes.filter(pk=pk).first()
        if class_obj is None:
            raise NotFound('Class not found.')

        term = Term.objects.filter(session__school=class_obj.school, is_active=True).select_related('session').first()
        if term is None:
            raise DRFValidationError({'detail': 'There is no active term. Ask your admin to set one.'})

        return user, class_obj, term

    def _pick_subject(self, user, class_obj, subject_id):
        if not str(subject_id).isdigit():
            raise DRFValidationError({'subject': 'Choose a subject.'})
        subject = allowed_subjects(user, class_obj).filter(pk=int(subject_id)).first()
        if subject is None:
            raise PermissionDenied('You cannot enter results for this subject in this class.')
        return subject

    def get(self, request, pk):
        user, class_obj, term = self._setup(request, pk)
        subjects = allowed_subjects(user, class_obj)
        enrolled_ids = list(
            Enrollment.objects.filter(class_assigned=class_obj, term=term).values_list('student_id', flat=True)
        )
        scored_counts = {}
        for scored_subject_id in Result.objects.filter(
            term=term, student_id__in=enrolled_ids
        ).values_list('subject_id', flat=True):
            scored_counts[scored_subject_id] = scored_counts.get(scored_subject_id, 0) + 1
        data = {
            'id': class_obj.id,
            'name': class_obj.name,
            'term': {'id': term.id, 'name': term.name, 'session': term.session.name},
            'limits': {'ca_max': int(CA_MAX), 'exam_max': int(EXAM_MAX)},
            'enrolled_count': len(enrolled_ids),
            'subjects': [
                {'id': s.id, 'name': s.name, 'code': s.code, 'scored': scored_counts.get(s.id, 0)}
                for s in subjects
            ],
            'subject': None,
            'students': [],
        }
        

        subject_id = request.query_params.get('subject')
        if subject_id:
            subject = self._pick_subject(user, class_obj, subject_id)
            data['subject'] = {'id': subject.id, 'name': subject.name, 'code': subject.code}

            enrollments = Enrollment.objects.filter(
                class_assigned=class_obj, term=term
            ).select_related('student__user')
            existing = {
                r.student_id: r
                for r in Result.objects.filter(subject=subject, term=term)
            }
            students = []
            for e in enrollments:
                result = existing.get(e.student_id)
                students.append({
                    'id': e.student_id,
                    'name': full_name(e.student.user),
                    'ca_score': str(result.ca_score) if result else None,
                    'exam_score': str(result.exam_score) if result else None,
                })
            students.sort(key=lambda s: s['name'].lower())
            data['students'] = students

        return Response(data)

    @transaction.atomic
    def post(self, request, pk):
        user, class_obj, term = self._setup(request, pk)
        subject = self._pick_subject(user, class_obj, request.data.get('subject'))

        records = request.data.get('records')
        if not isinstance(records, list) or len(records) == 0:
            raise DRFValidationError({'records': 'Send a list of students and scores.'})

        enrolled_ids = set(
            Enrollment.objects.filter(class_assigned=class_obj, term=term).values_list('student_id', flat=True)
        )

        cleaned = {}
        for item in records:
            if not isinstance(item, dict):
                raise DRFValidationError({'records': 'Each record needs a student and scores.'})
            student_id = item.get('student')
            if not isinstance(student_id, int) or student_id not in enrolled_ids:
                raise DRFValidationError({'records': f'Student {student_id} is not in this class.'})
            ca = to_score(item.get('ca_score'), 'CA score', CA_MAX)
            exam = to_score(item.get('exam_score'), 'Exam score', EXAM_MAX)
            cleaned[student_id] = (ca, exam)

        for student_id, (ca, exam) in cleaned.items():
            Result.objects.update_or_create(
                student_id=student_id,
                subject=subject,
                term=term,
                defaults={'ca_score': ca, 'exam_score': exam},
            )

        return Response({'saved': len(cleaned), 'subject': subject.id})