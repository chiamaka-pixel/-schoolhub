from django.conf import settings
from django.core.mail import send_mail
from django.dispatch import receiver
from django_rest_passwordreset.signals import reset_password_token_created


@receiver(reset_password_token_created)
def password_reset_token_created(sender, instance, reset_password_token, *args, **kwargs):
    # FRONTEND_URL comes from settings.py (which reads it from .env)
    frontend_url = settings.FRONTEND_URL.rstrip('/')
    reset_url = f"{frontend_url}/reset-password?token={reset_password_token.key}"

    send_mail(
        subject="Reset your SchoolHub password",
        message=f"Click the link below to reset your password:\n\n{reset_url}",
        from_email=settings.DEFAULT_FROM_EMAIL,
        recipient_list=[reset_password_token.user.email],
    )