from rest_framework.throttling import AnonRateThrottle


class PasswordResetThrottle(AnonRateThrottle):
    scope = 'password_reset'

    def get_rate(self):
      return '20/hour'  # TEMPORARY low number for testing