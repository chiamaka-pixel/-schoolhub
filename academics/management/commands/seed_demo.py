import os
from datetime import date, time, timedelta
from decimal import Decimal

from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from academics.models import (
    AcademicLevel,
    AcademicSession,
    Class,
    Enrollment,
    FeeStructure,
    FeeType,
    Result,
    Subject,
    Term,
    TimetableEntry,
)
from accounts.models import User
from schools.models import School
from staff.models import Teacher
from students.models import Student

DAYS = ['monday', 'tuesday', 'wednesday', 'thursday', 'friday']
STUDENTS = [
    ('Ada', 'Okafor'), ('Tunde', 'Bello'), ('Zainab', 'Musa'),
    ('Chidi', 'Eze'), ('Ife', 'Adeyemi'), ('Sade', 'Johnson'),
]


class Command(BaseCommand):
    help = 'Create a demo school with fake teachers, students, timetable and scores.'

    @transaction.atomic
    def handle(self, *args, **options):
        password = os.getenv('DEMO_PASSWORD')
        if not password:
            raise CommandError('Set the DEMO_PASSWORD setting first.')
        if School.objects.filter(name='Demo Academy').exists():
            self.stdout.write('Demo Academy already exists. Nothing changed.')
            return

        school = School.objects.create(name='Demo Academy', school_type='secondary')

        def make_user(username, role, first, last):
            return User.objects.create_user(
                username=username, email=f'{username}@demo.example', password=password,
                role=role, school=school, first_name=first, last_name=last,
            )

        make_user('demo_admin', 'school_admin', 'Demo', 'Admin')

        level = AcademicLevel.objects.create(school=school, name='JSS 1', order=1)
        session = AcademicSession.objects.create(school=school, name='2026/2027', is_active=True)
        term = Term.objects.create(session=session, name='First Term', is_active=True)
        klass = Class.objects.create(school=school, level=level, name='JSS 1 A')
        maths = Subject.objects.create(school=school, name='Mathematics', code='MTH101')
        english = Subject.objects.create(school=school, name='English Language', code='ENG101')

        teacher1_user = make_user('demo_teacher1', 'teacher', 'Grace', 'Nwosu')
        teacher2_user = make_user('demo_teacher2', 'teacher', 'Samuel', 'Adebayo')
        teacher1 = Teacher.objects.create(user=teacher1_user, school=school, department='Sciences')
        teacher2 = Teacher.objects.create(user=teacher2_user, school=school, department='Languages')

        for day in DAYS:
            TimetableEntry.objects.create(
                school=school, class_assigned=klass, subject=maths, teacher=teacher1,
                day_of_week=day, start_time=time(8, 0), end_time=time(9, 0),
            )
            TimetableEntry.objects.create(
                school=school, class_assigned=klass, subject=english, teacher=teacher2,
                day_of_week=day, start_time=time(9, 0), end_time=time(10, 0),
            )

        parent = make_user('demo_parent', 'parent', 'Ngozi', 'Okafor')

        for i, (first, last) in enumerate(STUDENTS):
            user = make_user(f'demo_student{i + 1}', 'student', first, last)
            student = Student.objects.create(
                user=user, school=school, parent=parent if i == 0 else None,
            )
            Enrollment.objects.create(
                student=student, class_assigned=klass, session=session, term=term,
            )
            Result.objects.create(
                student=student, subject=maths, term=term,
                ca_score=Decimal(22 + (i * 3) % 17), exam_score=Decimal(32 + (i * 7) % 27),
            )
            if i < 4:
                Result.objects.create(
                    student=student, subject=english, term=term,
                    ca_score=Decimal(20 + (i * 5) % 19), exam_score=Decimal(30 + (i * 9) % 29),
                )

        tuition = FeeType.objects.create(school=school, name='Tuition', category='tuition')
        FeeStructure.objects.create(
            school=school, class_assigned=klass, session=session, term=term,
            fee_type=tuition, amount=Decimal('150000'), due_date=date.today() + timedelta(days=30),
        )

        self.stdout.write(self.style.SUCCESS('Demo Academy created.'))
        self.stdout.write('Logins (all use the DEMO_PASSWORD setting): '
                          'demo_admin, demo_teacher1, demo_teacher2, demo_parent, demo_student1..6')