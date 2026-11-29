from datetime import date
from decimal import Decimal

from rest_framework.test import APITestCase

from .models import FeeStructure, InvoiceLineItem, Result, StudentDiscount, Attendance
from .tests_isolation import build_school, rows
from .tests_isolation_people import add_people


class RoleRulesInsideOneSchool(APITestCase):
    @classmethod
    def setUpTestData(cls):
        cls.a = build_school('School A', 'a')
        add_people(cls.a, 'a')
        a = cls.a
        structure = FeeStructure.objects.create(
            school=a.school, class_assigned=a.klass, session=a.session, term=a.term,
            fee_type=a.fee_type, amount=Decimal('100.00'), due_date=date(2026, 12, 31),
        )
        cls.discount = StudentDiscount.objects.create(
            student=a.p2.student, scope='all', discount_type='fixed', value=Decimal('10.00'),
            reason='Scholarship', valid_from=date(2026, 1, 1),
        )
        cls.line_item = InvoiceLineItem.objects.create(
            invoice=a.p2.invoice, enrollment=a.p2.enrollment, fee_structure=structure,
            amount=Decimal('100.00'), discount_amount=Decimal('0.00'), net_amount=Decimal('100.00'),
        )

    def ids(self, url):
        response = self.client.get(url)
        if response.status_code == 200:
            return {row['id'] for row in rows(response)}
        self.assertIn(response.status_code, (403, 404))
        return set()

    def test_unassigned_teacher_cannot_change_results_or_attendance(self):
        self.client.force_authenticate(user=self.a.teacher_user)
        p1 = self.a.p1
        with self.subTest(action='edit result'):
            response = self.client.patch(f'/api/results/{p1.result.id}/', {'ca_score': '1.00'}, format='json')
            self.assertIn(response.status_code, (403, 404))
            p1.result.refresh_from_db()
            self.assertNotEqual(p1.result.ca_score, Decimal('1.00'))
        with self.subTest(action='delete result'):
            response = self.client.delete(f'/api/results/{p1.result.id}/')
            self.assertIn(response.status_code, (403, 404))
            self.assertTrue(Result.objects.filter(pk=p1.result.id).exists())
        with self.subTest(action='edit attendance'):
            response = self.client.patch(f'/api/attendance/{p1.attendance.id}/', {'status': 'absent'}, format='json')
            self.assertIn(response.status_code, (403, 404))
            p1.attendance.refresh_from_db()
            self.assertEqual(p1.attendance.status, 'present')
        with self.subTest(action='delete attendance'):
            response = self.client.delete(f'/api/attendance/{p1.attendance.id}/')
            self.assertIn(response.status_code, (403, 404))
            self.assertTrue(Attendance.objects.filter(pk=p1.attendance.id).exists())

    def test_non_admins_cannot_change_school_setup(self):
        for label, user in (
            ('teacher', self.a.teacher_user),
            ('student', self.a.p1.user),
            ('parent', self.a.parent),
        ):
            with self.subTest(role=label):
                self.client.force_authenticate(user=user)
                response = self.client.patch(f'/api/classes/{self.a.klass.id}/', {'name': 'Changed'}, format='json')
                self.assertIn(response.status_code, (403, 404))
                self.a.klass.refresh_from_db()
                self.assertEqual(self.a.klass.name, 'Class a')

    def test_students_and_parents_cannot_open_classmates(self):
        p2 = self.a.p2.student
        for label, user in (('student', self.a.p1.user), ('parent', self.a.parent)):
            with self.subTest(role=label):
                self.client.force_authenticate(user=user)
                self.assertNotIn(p2.id, self.ids('/api/students/'))
                response = self.client.get(f'/api/students/{p2.id}/')
                self.assertIn(response.status_code, (403, 404))

    def test_students_and_parents_cannot_read_discounts_or_line_items(self):
        cases = (
            ('/api/studentdiscounts/', self.discount),
            ('/api/invoicelineitems/', self.line_item),
        )
        for label, user in (('student', self.a.p1.user), ('parent', self.a.parent)):
            self.client.force_authenticate(user=user)
            for url, obj in cases:
                with self.subTest(role=label, url=url):
                    self.assertNotIn(obj.id, self.ids(url))
                    response = self.client.get(f'{url}{obj.id}/')
                    self.assertIn(response.status_code, (403, 404))

    def test_teacher_cannot_see_fee_records(self):
        self.client.force_authenticate(user=self.a.teacher_user)
        cases = (
            ('/api/invoices/', self.a.p1.invoice),
            ('/api/payments/', self.a.p1.payment),
            ('/api/studentdiscounts/', self.discount),
            ('/api/invoicelineitems/', self.line_item),
        )
        for url, obj in cases:
            with self.subTest(url=url):
                self.assertNotIn(obj.id, self.ids(url))

    def test_unassigned_teacher_cannot_open_class_overview(self):
        self.client.force_authenticate(user=self.a.teacher_user)
        response = self.client.get(f'/api/classes/{self.a.klass.id}/overview/')
        self.assertIn(response.status_code, (403, 404))

    def test_unassigned_teacher_cannot_save_class_attendance(self):
        self.client.force_authenticate(user=self.a.teacher_user)
        body = {'date': '2026-11-25', 'records': [{'student': self.a.p1.student.id, 'status': 'absent'}]}
        response = self.client.post(f'/api/classes/{self.a.klass.id}/attendance/', body, format='json')
        self.assertIn(response.status_code, (403, 404))
        self.a.p1.attendance.refresh_from_db()
        self.assertEqual(self.a.p1.attendance.status, 'present')

    def test_assigned_teacher_can_still_do_their_job(self):
        from .models import Subject, TimetableEntry
        a = self.a
        TimetableEntry.objects.create(
            school=a.school, class_assigned=a.klass, subject=a.subject, teacher=a.teacher,
            day_of_week='tuesday', start_time='10:00', end_time='11:00',
        )
        self.client.force_authenticate(user=a.teacher_user)
        with self.subTest(action='edit own subject result'):
            response = self.client.patch(f'/api/results/{a.p1.result.id}/', {'ca_score': '15.00'}, format='json')
            self.assertEqual(response.status_code, 200)
        with self.subTest(action='edit attendance in own class'):
            response = self.client.patch(f'/api/attendance/{a.p1.attendance.id}/', {'status': 'late'}, format='json')
            self.assertEqual(response.status_code, 200)
        with self.subTest(action='open own class'):
            self.assertEqual(self.client.get(f'/api/classes/{a.klass.id}/overview/').status_code, 200)
        with self.subTest(action='cannot edit a subject they do not teach'):
            other = Subject.objects.create(school=a.school, name='Other', code='OTH')
            result = Result.objects.create(student=a.p1.student, subject=other, term=a.term)
            response = self.client.patch(f'/api/results/{result.id}/', {'ca_score': '5.00'}, format='json')
            self.assertIn(response.status_code, (403, 404))
