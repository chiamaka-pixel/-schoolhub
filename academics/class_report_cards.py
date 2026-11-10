from decimal import Decimal

from rest_framework.exceptions import NotFound, PermissionDenied
from rest_framework.exceptions import ValidationError as DRFValidationError
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from .class_results import allowed_subjects, full_name
from .models import Class, Enrollment, Result, Term


def grade_for(total):
    if total >= 70:
        return 'A'
    if total >= 60:
        return 'B'
    if total >= 50:
        return 'C'
    if total >= 45:
        return 'D'
    if total >= 40:
        return 'E'
    return 'F'


def ordinal(n):
    if 10 <= n % 100 <= 20:
        suffix = 'th'
    else:
        suffix = {1: 'st', 2: 'nd', 3: 'rd'}.get(n % 10, 'th')
    return f'{n}{suffix}'


class ClassReportCardsView(APIView):
    """Report cards for every student in one class, for the active term."""
    permission_classes = [IsAuthenticated]

    def get(self, request, pk):
        user = request.user
        allowed_roles = (user.Role.SUPER_ADMIN, user.Role.SCHOOL_ADMIN, user.Role.TEACHER)
        if user.role not in allowed_roles:
            raise PermissionDenied('Only admins and teachers can view report cards.')

        if user.role == user.Role.SUPER_ADMIN:
            classes = Class.objects.all()
        else:
            classes = Class.objects.filter(school=user.school)
        class_obj = classes.filter(pk=pk).first()
        if class_obj is None:
            raise NotFound('Class not found.')

        # A teacher must teach in this class to see its report cards.
        if user.role == user.Role.TEACHER and not allowed_subjects(user, class_obj).exists():
            raise PermissionDenied('You do not teach in this class.')

        term = Term.objects.filter(
            session__school=class_obj.school, is_active=True
        ).select_related('session').first()
        if term is None:
            raise DRFValidationError({'detail': 'There is no active term. Ask your admin to set one.'})

        enrollments = list(
            Enrollment.objects.filter(class_assigned=class_obj, term=term).select_related('student__user')
        )
        student_ids = [e.student_id for e in enrollments]

        results_by_student = {}
        results = (
            Result.objects.filter(student_id__in=student_ids, term=term)
            .select_related('subject')
            .order_by('subject__name')
        )
        for r in results:
            results_by_student.setdefault(r.student_id, []).append(r)

        cards = []
        for e in enrollments:
            rows = results_by_student.get(e.student_id, [])
            subjects = []
            grand_total = Decimal('0.00')
            for r in rows:
                total = r.ca_score + r.exam_score
                grand_total += total
                subjects.append({
                    'subject': r.subject.name,
                    'code': r.subject.code,
                    'ca_score': str(r.ca_score),
                    'exam_score': str(r.exam_score),
                    'total': str(total),
                    'grade': grade_for(total),
                })
            average = (grand_total / len(rows)).quantize(Decimal('0.01')) if rows else None
            cards.append({
                'student': {'id': e.student_id, 'name': full_name(e.student.user)},
                'subjects': subjects,
                'subjects_count': len(subjects),
                'total': str(grand_total),
                'average': str(average) if average is not None else None,
                'grade': grade_for(average) if average is not None else None,
                'position': None,
                'position_text': None,
                '_grand_total': grand_total,
            })

        # Position: highest total is 1st. Students with the same total share a position.
        ranked = sorted(
            [c for c in cards if c['subjects_count'] > 0],
            key=lambda c: c['_grand_total'],
            reverse=True,
        )
        for index, card in enumerate(ranked):
            if index > 0 and card['_grand_total'] == ranked[index - 1]['_grand_total']:
                card['position'] = ranked[index - 1]['position']
            else:
                card['position'] = index + 1
            card['position_text'] = ordinal(card['position'])

        for card in cards:
            del card['_grand_total']

        cards.sort(key=lambda c: c['student']['name'].lower())

        return Response({
            'school': getattr(class_obj.school, 'name', ''),
            'class': {'id': class_obj.id, 'name': class_obj.name},
            'term': {'id': term.id, 'name': term.name, 'session': term.session.name},
            'ranked_count': len(ranked),
            'cards': cards,
        })