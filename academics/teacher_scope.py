from .models import Enrollment, Term, TimetableEntry


def _is_admin(user):
    return user.role in (user.Role.SUPER_ADMIN, user.Role.SCHOOL_ADMIN)


def _same_school(user, *objects):
    if user.role == user.Role.SUPER_ADMIN:
        return True
    return all(obj.school_id == user.school_id for obj in objects)


def teaches_class(user, class_obj, subject=None):
    """True if this user is a teacher with a timetable slot in this class (and subject, if given)."""
    teacher = getattr(user, 'teacher_profile', None)
    if teacher is None:
        return False
    entries = TimetableEntry.objects.filter(teacher=teacher, class_assigned=class_obj)
    if subject is not None:
        entries = entries.filter(subject=subject)
    return entries.exists()


def can_manage_scores(user, student, subject, term=None):
    """Admins in the same school, or the teacher of this subject in this student's class."""
    if not _same_school(user, student, subject):
        return False
    if _is_admin(user):
        return True
    if user.role != user.Role.TEACHER:
        return False
    teacher = getattr(user, 'teacher_profile', None)
    if teacher is None:
        return False
    if term is None:
        term = Term.objects.filter(session__school=student.school, is_active=True).first()
    class_ids = list(
        Enrollment.objects.filter(student=student, term=term).values_list('class_assigned_id', flat=True)
    )
    return TimetableEntry.objects.filter(
        teacher=teacher, subject=subject, class_assigned_id__in=class_ids
    ).exists()


def can_manage_attendance(user, student, class_obj):
    """Admins in the same school, or a teacher with a timetable slot in this class."""
    if not _same_school(user, student, class_obj):
        return False
    if _is_admin(user):
        return True
    if user.role != user.Role.TEACHER:
        return False
    return teaches_class(user, class_obj)