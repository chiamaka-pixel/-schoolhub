from rest_framework.throttling import AnonRateThrottle


class PasswordResetThrottle(AnonRateThrottle):
    scope = 'password_reset'

    def get_rate(self):
      return '20/hour'  # TEMPORARY low number for testing

class LoginThrottle(AnonRateThrottle):
    """Limits login requests per internet address."""
    scope = 'login'

    def get_rate(self):
           return '60/hour'