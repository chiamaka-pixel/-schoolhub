import os
from datetime import timedelta

from django.utils import timezone
from rest_framework.authentication import TokenAuthentication
from rest_framework.exceptions import AuthenticationFailed


def token_lifetime():
    return timedelta(days=int(os.getenv('TOKEN_LIFETIME_DAYS', '7')))


def token_is_expired(token):
    return timezone.now() - token.created > token_lifetime()


class ExpiringTokenAuthentication(TokenAuthentication):
    """Normal token login, but tokens stop working after a number of days."""

    def authenticate_credentials(self, key):
        user, token = super().authenticate_credentials(key)
        if token_is_expired(token):
            token.delete()
            raise AuthenticationFailed('Your session has expired. Please log in again.')
        return (user, token)