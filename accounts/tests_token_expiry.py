from datetime import timedelta

from django.utils import timezone
from rest_framework.authtoken.models import Token
from rest_framework.test import APITestCase

from accounts.models import User
from schools.models import School


class TokenExpiryTests(APITestCase):
    def setUp(self):
        school = School.objects.create(name='Token School', school_type='secondary')
        self.user = User.objects.create_user(
            username='tok_user', email='tok@example.com', password='pass12345',
            role='school_admin', school=school,
        )

    def get_classes(self, key):
        self.client.credentials(HTTP_AUTHORIZATION=f'Token {key}')
        return self.client.get('/api/classes/')

    def test_fresh_token_works(self):
        token = Token.objects.create(user=self.user)
        self.assertEqual(self.get_classes(token.key).status_code, 200)

    def test_old_token_is_refused(self):
        token = Token.objects.create(user=self.user)
        Token.objects.filter(pk=token.pk).update(created=timezone.now() - timedelta(days=30))
        self.assertIn(self.get_classes(token.key).status_code, (401, 403))

    def test_login_after_expiry_gives_new_working_token(self):
        old = Token.objects.create(user=self.user)
        Token.objects.filter(pk=old.pk).update(created=timezone.now() - timedelta(days=30))
        self.client.credentials()
        response = self.client.post(
            '/api/login/', {'username': 'tok_user', 'password': 'pass12345'}, format='json',
        )
        self.assertEqual(response.status_code, 200)
        new_key = response.json()['token']
        self.assertNotEqual(new_key, old.key)
        self.assertEqual(self.get_classes(new_key).status_code, 200)

    def test_login_works_even_with_a_stale_token_header(self):
        # stale_token_header: the browser may still send an old token when logging in
        self.client.credentials(HTTP_AUTHORIZATION='Token not-a-real-token')
        response = self.client.post(
            '/api/login/', {'username': 'tok_user', 'password': 'pass12345'}, format='json',
        )
        self.assertEqual(response.status_code, 200)
