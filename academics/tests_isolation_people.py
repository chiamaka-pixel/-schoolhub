from datetime import date
from types import SimpleNamespace

from django.utils import timezone
from rest_framework.test import APITestCase

from accounts.models import User
from staff.models import Teacher
from students.models import Student

from .models import Attendance, Enrollment, Invoice, LessonLog, Payment, Result
from .tests_isolation import build_school, rows

LISTS = [
    ('/api/students/', 'student'),
    ('/api/enrollments/', 'enrollment'),
    ('/api/invoices/', 'invoice'),
    ('/api/payments/', 'payment'),
    ('/api/results/', 'result'),
    ('/api/attendance/', 'attendance'),
]


def add_people(data, tag):
    def make_student(suffix, parent=None):
        user = User.objects.create_user(
            username=f'stu_{tag}{suffix}',
            email=f'stu_{tag}{suffix}@example.com',
            password='pass12345',
            role='student',
            school=data.school,
        )
        student = Student.objects.create(user=user, school=data.school, parent=parent)
        enrollment = Enrollment.objects.create(
            student=student, class_assigned=data.klass, session=data.session, term=data.term,
        )
        invoice = Invoice.objects.create(
            student=student, enrollment=enrollment, school=data.school,
            session=data.session, term=data.term, due_date=date(2026, 12, 31),
        )
        payment = Payment.objects.create(
            invoice=invoice, school=data.school, amount=100, payment_method='cash',
            receipt_number=f'RCT-{tag}{suffix}', paid_at=timezone.now(),
        )
        result = Result.objects.create(student=student, subject=data.subject, term=data.term)
        attendance = Attendance.objects.create(
            student=student, class_assigned=data.klass, date=date(2026, 11, 25), status='present',
        )
        return SimpleNamespace(
            user=user, student=student, enrollment=enrollment, invoice=invoice,
            payment=payment, result=result, attendance=attendance,
        )

    data.parent = User.objects.create_user(
        username=f'parent_{tag}', email=f'parent_{tag}@example.com',
        password='pass12345', role='parent', school=data.school,
    )
    data.p1 = make_student('1', parent=data.parent)
    data.p2 = make_student('2')
    data.teacher_user = User.objects.create_user(
        username=f'teacher_{tag}', email=f'teacher_{tag}@example.com',
        password='pass12345', role='teacher', school=data.school,
    )
    data.teacher = Teacher.objects.create(user=data.teacher_user, school=data.school)


class PeopleIsolationTests(APITestCase):
    @classmethod
    def setUpTestData(cls):
        cls.a = build_school('School A', 'a')
        cls.b = build_school('School B', 'b')
        add_people(cls.a, 'a')
        add_people(cls.b, 'b')

    def ids(self, url):
        response = self.client.get(url)
        if response.status_code == 200:
            return {row['id'] for row in rows(response)}
        self.assertIn(response.status_code, (403, 404))
        return set()

    def test_admin_lists_only_own_school(self):
        self.client.force_authenticate(user=self.a.admin)
        for url, attr in LISTS:
            with self.subTest(url=url):
                response = self.client.get(url)
                self.assertEqual(response.status_code, 200)
                ids = {row['id'] for row in rows(response)}
                self.assertIn(getattr(self.a.p1, attr).id, ids)
                self.assertNotIn(getattr(self.b.p1, attr).id, ids)
        with self.subTest(url='/api/teachers/'):
            response = self.client.get('/api/teachers/')
            self.assertEqual(response.status_code, 200)
            ids = {row['id'] for row in rows(response)}
            self.assertIn(self.a.teacher.id, ids)
            self.assertNotIn(self.b.teacher.id, ids)

    def test_admin_cannot_open_other_school_records(self):
        self.client.force_authenticate(user=self.a.admin)
        urls = [f'{url}{getattr(self.b.p1, attr).id}/' for url, attr in LISTS]
        urls.append(f'/api/teachers/{self.b.teacher.id}/')
        for url in urls:
            with self.subTest(url=url):
                self.assertIn(self.client.get(url).status_code, (403, 404))

    def test_admin_cannot_void_pay_or_invoice_other_school(self):
        self.client.force_authenticate(user=self.a.admin)
        b = self.b.p1
        with self.subTest(action='void'):
            response = self.client.post(
                f'/api/payments/{b.payment.id}/void/', {'void_reason': 'test'}, format='json',
            )
            self.assertIn(response.status_code, (403, 404))
            b.payment.refresh_from_db()
            self.assertEqual(b.payment.status, 'completed')
        with self.subTest(action='record payment'):
            self.client.post(
                '/api/payments/',
                {
                    'invoice': b.invoice.id,
                    'amount': '10.00',
                    'payment_method': 'cash',
                    'paid_at': timezone.now().isoformat(),
                },
                format='json',
            )
            self.assertEqual(Payment.objects.filter(invoice=b.invoice).count(), 1)
        with self.subTest(action='generate invoice'):
            response = self.client.post(f'/api/invoices/generate/{b.enrollment.id}/')
            self.assertIn(response.status_code, (403, 404))

    def test_admin_cannot_enrol_other_school_student(self):
        self.client.force_authenticate(user=self.a.admin)
        self.client.post(
            '/api/enrollments/',
            {
                'student': self.b.p1.student.id,
                'class_assigned': self.a.klass.id,
                'session': self.a.session.id,
                'term': self.a.term.id,
            },
            format='json',
        )
        self.assertFalse(
            Enrollment.objects.filter(student=self.b.p1.student, class_assigned=self.a.klass).exists()
        )

    def test_teacher_sees_nothing_from_other_school(self):
        self.client.force_authenticate(user=self.a.teacher_user)
        for url, attr in LISTS:
            with self.subTest(url=url):
                self.assertNotIn(getattr(self.b.p1, attr).id, self.ids(url))
        with self.subTest(url='/api/teachers/'):
            self.assertNotIn(self.b.teacher.id, self.ids('/api/teachers/'))
        with self.subTest(action='start lesson on other school slot'):
            response = self.client.post(
                '/api/teaching/start/', {'timetable_entry': self.b.slot.id}, format='json',
            )
            self.assertEqual(response.status_code, 404)
            self.assertFalse(LessonLog.objects.filter(timetable_entry=self.b.slot).exists())

    def test_student_sees_only_own_records(self):
        self.client.force_authenticate(user=self.a.p1.user)
        for url, attr in LISTS:
            with self.subTest(url=url):
                ids = self.ids(url)
                self.assertNotIn(getattr(self.b.p1, attr).id, ids)
                if url != '/api/students/':
                    self.assertNotIn(getattr(self.a.p2, attr).id, ids)

    def test_parent_sees_only_own_child(self):
        self.client.force_authenticate(user=self.a.parent)
        for url, attr in LISTS:
            with self.subTest(url=url):
                ids = self.ids(url)
                self.assertNotIn(getattr(self.b.p1, attr).id, ids)
                self.assertNotIn(getattr(self.a.p2, attr).id, ids)