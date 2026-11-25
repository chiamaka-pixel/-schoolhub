from types import SimpleNamespace

from rest_framework.test import APITestCase

from accounts.models import User
from schools.models import School

from .models import (
    AcademicLevel,
    AcademicSession,
    Class,
    FeeType,
    Subject,
    Term,
    TimetableEntry,
)


def rows(response):
    data = response.json()
    if isinstance(data, dict) and 'results' in data:
        return data['results']
    return data


def build_school(name, tag):
    school = School.objects.create(name=name, school_type='secondary')
    admin = User.objects.create_user(
        username=f'admin_{tag}',
        email=f'admin_{tag}@example.com',
        password='pass12345',
        role='school_admin',
        school=school,
    )
    level = AcademicLevel.objects.create(school=school, name=f'Level {tag}', order=1)
    session = AcademicSession.objects.create(school=school, name=f'2026/{tag}', is_active=True)
    term = Term.objects.create(session=session, name=f'Term {tag}', is_active=True)
    klass = Class.objects.create(school=school, level=level, name=f'Class {tag}')
    subject = Subject.objects.create(school=school, name=f'Subject {tag}', code=f'S{tag}')
    fee_type = FeeType.objects.create(school=school, name=f'Fee {tag}')
    slot = TimetableEntry.objects.create(
        school=school,
        class_assigned=klass,
        subject=subject,
        day_of_week='monday',
        start_time='08:00',
        end_time='09:00',
    )
    return SimpleNamespace(
        school=school, admin=admin, level=level, session=session, term=term,
        klass=klass, subject=subject, fee_type=fee_type, slot=slot,
    )


class SchoolIsolationTests(APITestCase):
    @classmethod
    def setUpTestData(cls):
        cls.a = build_school('School A', 'a')
        cls.b = build_school('School B', 'b')

    def setUp(self):
        self.client.force_authenticate(user=self.a.admin)

    def test_lists_show_only_own_school(self):
        cases = [
            ('/api/classes/', 'klass'),
            ('/api/subjects/', 'subject'),
            ('/api/levels/', 'level'),
            ('/api/sessions/', 'session'),
            ('/api/terms/', 'term'),
            ('/api/feetypes/', 'fee_type'),
            ('/api/timetable/', 'slot'),
        ]
        for url, attr in cases:
            with self.subTest(url=url):
                response = self.client.get(url)
                self.assertEqual(response.status_code, 200)
                ids = {row['id'] for row in rows(response)}
                self.assertIn(getattr(self.a, attr).id, ids)
                self.assertNotIn(getattr(self.b, attr).id, ids)

    def test_cannot_open_other_school_objects(self):
        b = self.b
        urls = [
            f'/api/classes/{b.klass.id}/',
            f'/api/subjects/{b.subject.id}/',
            f'/api/levels/{b.level.id}/',
            f'/api/sessions/{b.session.id}/',
            f'/api/terms/{b.term.id}/',
            f'/api/feetypes/{b.fee_type.id}/',
            f'/api/timetable/{b.slot.id}/',
            f'/api/schools/{b.school.id}/',
            f'/api/classes/{b.klass.id}/overview/',
            f'/api/classes/{b.klass.id}/results/',
            f'/api/classes/{b.klass.id}/report-cards/',
        ]
        for url in urls:
            with self.subTest(url=url):
                self.assertIn(self.client.get(url).status_code, (403, 404))

    def test_cannot_change_or_delete_other_school_objects(self):
        url = f'/api/classes/{self.b.klass.id}/'
        with self.subTest(action='patch'):
            response = self.client.patch(url, {'name': 'Hacked'}, format='json')
            self.assertIn(response.status_code, (403, 404))
        with self.subTest(action='delete'):
            response = self.client.delete(url)
            self.assertIn(response.status_code, (403, 404))
        self.b.klass.refresh_from_db()
        self.assertEqual(self.b.klass.name, 'Class b')

    def test_cannot_create_inside_other_school(self):
        self.client.post(
            '/api/classes/',
            {'school': self.b.school.id, 'level': self.b.level.id, 'name': 'Injected'},
            format='json',
        )
        self.assertFalse(Class.objects.filter(name='Injected').exists())
        self.client.post(
            '/api/subjects/',
            {'school': self.b.school.id, 'name': 'Injected', 'code': 'INJ'},
            format='json',
        )
        self.assertFalse(Subject.objects.filter(code='INJ', school=self.b.school).exists())

    def test_cannot_write_attendance_or_results_for_other_school(self):
        body = {'date': '2026-11-25', 'records': []}
        for tail in ('attendance', 'results'):
            with self.subTest(endpoint=tail):
                url = f'/api/classes/{self.b.klass.id}/{tail}/'
                self.assertIn(self.client.post(url, body, format='json').status_code, (403, 404))

    def test_anonymous_gets_nothing(self):
        self.client.force_authenticate(user=None)
        self.assertIn(self.client.get('/api/classes/').status_code, (401, 403))