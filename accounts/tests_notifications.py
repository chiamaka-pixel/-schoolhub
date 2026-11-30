from rest_framework.test import APITestCase

from academics.tests_isolation import build_school
from academics.tests_isolation_people import add_people

from .models import Notification
from .notifications import notify


class NotificationTests(APITestCase):
    @classmethod
    def setUpTestData(cls):
        cls.a = build_school('School A', 'a')
        cls.b = build_school('School B', 'b')
        add_people(cls.a, 'a')
        add_people(cls.b, 'b')

    def mark_absent(self, status='absent'):
        self.client.force_authenticate(user=self.a.admin)
        body = {'date': '2026-11-25', 'records': [{'student': self.a.p1.student.id, 'status': status}]}
        response = self.client.post(f'/api/classes/{self.a.klass.id}/attendance/', body, format='json')
        self.assertEqual(response.status_code, 200)

    def test_parent_is_told_when_child_is_marked_absent(self):
        self.mark_absent()
        self.client.force_authenticate(user=self.a.parent)
        data = self.client.get('/api/notifications/').json()
        self.assertEqual(data['unread_count'], 1)
        self.assertIn('absent', data['results'][0]['title'])

    def test_saving_the_same_status_twice_does_not_repeat_it(self):
        self.mark_absent()
        self.mark_absent()
        self.assertEqual(Notification.objects.filter(user=self.a.parent).count(), 1)

    def test_present_does_not_notify(self):
        self.mark_absent('present')
        self.assertEqual(Notification.objects.filter(user=self.a.parent).count(), 0)

    def test_mark_read_and_mark_all_read(self):
        notify(self.a.parent, 'One')
        notify(self.a.parent, 'Two')
        self.client.force_authenticate(user=self.a.parent)
        data = self.client.get('/api/notifications/').json()
        self.assertEqual(data['unread_count'], 2)
        first_id = data['results'][0]['id']
        self.assertEqual(self.client.post(f'/api/notifications/{first_id}/read/').status_code, 200)
        self.assertEqual(self.client.get('/api/notifications/').json()['unread_count'], 1)
        self.assertEqual(self.client.post('/api/notifications/read-all/').status_code, 200)
        self.assertEqual(self.client.get('/api/notifications/').json()['unread_count'], 0)

    def test_people_only_see_and_touch_their_own(self):
        other = notify(self.b.parent, 'Private to school B')
        self.client.force_authenticate(user=self.a.parent)
        titles = [n['title'] for n in self.client.get('/api/notifications/').json()['results']]
        self.assertNotIn('Private to school B', titles)
        self.assertEqual(self.client.post(f'/api/notifications/{other.id}/read/').status_code, 404)
        other.refresh_from_db()
        self.assertFalse(other.is_read)

    def test_anonymous_gets_nothing(self):
        self.client.force_authenticate(user=None)
        self.assertIn(self.client.get('/api/notifications/').status_code, (401, 403))