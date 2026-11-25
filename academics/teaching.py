from django.db import IntegrityError, transaction
from django.utils import timezone
from rest_framework.exceptions import NotFound, PermissionDenied
from rest_framework.exceptions import ValidationError as DRFValidationError
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import Class, LessonLog, SchemeTopic, Subject, Term, TimetableEntry

DAY_NAMES = ['monday', 'tuesday', 'wednesday', 'thursday', 'friday', 'saturday', 'sunday']


def get_teacher(user):
    if user.role != user.Role.TEACHER:
        raise PermissionDenied('Only teachers can use the lesson log.')
    teacher = getattr(user, 'teacher_profile', None)
    if teacher is None:
        raise PermissionDenied('No teacher profile was found for this account.')
    return teacher


def get_active_term(user):
    term = Term.objects.filter(session__school=user.school, is_active=True).select_related('session').first()
    if term is None:
        raise DRFValidationError({'detail': 'There is no active term. Ask your admin to set one.'})
    return term


def lesson_data(log):
    return {
        'id': log.id,
        'status': 'done' if log.ended_at else 'in_progress',
        'started_at': timezone.localtime(log.started_at).isoformat(),
        'ended_at': timezone.localtime(log.ended_at).isoformat() if log.ended_at else None,
        'topic': log.topic.title if log.topic else (log.topic_note or None),
    }


class TeachingTodayView(APIView):
    """A teacher's timetable for today, with the state of each lesson."""
    permission_classes = [IsAuthenticated]

    def get(self, request):
        user = request.user
        teacher = get_teacher(user)
        term = get_active_term(user)

        today = timezone.localdate()
        day = DAY_NAMES[today.weekday()]

        entries = (
            TimetableEntry.objects.filter(teacher=teacher, school=user.school, day_of_week=day)
            .select_related('class_assigned', 'subject')
            .order_by('start_time')
        )
        logs = (
            LessonLog.objects.filter(teacher=teacher, date=today)
            .select_related('topic', 'class_assigned', 'subject')
        )
        by_entry = {l.timetable_entry_id: l for l in logs if l.timetable_entry_id}

        slots = []
        for e in entries:
            log = by_entry.get(e.id)
            slots.append({
                'entry_id': e.id,
                'class': {'id': e.class_assigned_id, 'name': e.class_assigned.name},
                'subject': {'id': e.subject_id, 'name': e.subject.name, 'code': e.subject.code},
                'start_time': e.start_time.strftime('%H:%M'),
                'end_time': e.end_time.strftime('%H:%M'),
                'lesson': lesson_data(log) if log else None,
            })

        other = []
        for l in logs:
            if l.timetable_entry_id is None:
                item = lesson_data(l)
                item['class'] = {'id': l.class_assigned_id, 'name': l.class_assigned.name}
                item['subject'] = {'id': l.subject_id, 'name': l.subject.name, 'code': l.subject.code}
                other.append(item)

        return Response({
            'date': today.isoformat(),
            'day': day,
            'term': {'id': term.id, 'name': term.name, 'session': term.session.name},
            'slots': slots,
            'other_lessons': other,
        })


class TeachingStartView(APIView):
    """Start a lesson. Send a timetable_entry, or a class_assigned and subject for an off-timetable lesson."""
    permission_classes = [IsAuthenticated]

    def post(self, request):
        user = request.user
        teacher = get_teacher(user)
        term = get_active_term(user)
        data = request.data

        entry = None
        entry_id = data.get('timetable_entry')
        if entry_id not in (None, ''):
            if not str(entry_id).isdigit():
                raise DRFValidationError({'timetable_entry': 'Choose a timetable slot.'})
            entry = (
                TimetableEntry.objects.filter(pk=int(entry_id), teacher=teacher, school=user.school)
                .select_related('class_assigned', 'subject')
                .first()
            )
            if entry is None:
                raise NotFound('Timetable slot not found.')
            class_obj = entry.class_assigned
            subject = entry.subject
        else:
            class_id = data.get('class_assigned')
            subject_id = data.get('subject')
            if not str(class_id).isdigit() or not str(subject_id).isdigit():
                raise DRFValidationError({'detail': 'Choose a timetable slot, or a class and a subject.'})
            class_obj = Class.objects.filter(pk=int(class_id), school=user.school).first()
            subject = Subject.objects.filter(pk=int(subject_id), school=user.school).first()
            if class_obj is None or subject is None:
                raise NotFound('Class or subject not found.')

        topic = None
        topic_id = data.get('topic')
        if topic_id not in (None, ''):
            if not str(topic_id).isdigit():
                raise DRFValidationError({'topic': 'Choose a topic from the list.'})
            topic = SchemeTopic.objects.filter(
                pk=int(topic_id), school=user.school, term=term,
                class_assigned=class_obj, subject=subject,
            ).first()
            if topic is None:
                raise DRFValidationError({'topic': 'That topic does not belong to this class and subject.'})

        topic_note = str(data.get('topic_note') or '').strip()[:200]

        today = timezone.localdate()
        if LessonLog.objects.filter(teacher=teacher, date=today, ended_at__isnull=True).exists():
            raise DRFValidationError({'detail': 'End your current lesson before starting another.'})

        try:
            with transaction.atomic():
                log = LessonLog.objects.create(
                    school=user.school,
                    term=term,
                    teacher=teacher,
                    class_assigned=class_obj,
                    subject=subject,
                    timetable_entry=entry,
                    topic=topic,
                    topic_note=topic_note,
                    date=today,
                    started_at=timezone.now(),
                )
        except IntegrityError:
            raise DRFValidationError({'detail': 'This lesson has already been logged today.'})

        return Response(lesson_data(log), status=201)


class TeachingEndView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, pk):
        teacher = get_teacher(request.user)
        log = LessonLog.objects.filter(pk=pk, teacher=teacher).select_related('topic').first()
        if log is None:
            raise NotFound('Lesson not found.')
        if log.ended_at is not None:
            raise DRFValidationError({'detail': 'This lesson has already ended.'})
        log.ended_at = timezone.now()
        log.save(update_fields=['ended_at'])
        return Response(lesson_data(log))