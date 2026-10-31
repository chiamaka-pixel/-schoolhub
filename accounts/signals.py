from django.conf import settings
from django.core.mail import send_mail
from django.dispatch import receiver
from django_rest_passwordreset.signals import reset_password_token_created


@receiver(reset_password_token_created)
def password_reset_token_created(sender, instance, reset_password_token, *args, **kwargs):
    send_mail(
        subject="Your SchoolHub password reset code",
        message=(
            f"Your password reset code is: {reset_password_token.key}\n\n"
            "It works once and expires in 10 minutes.\n"
            "If you did not ask for this, ignore this email. Your password has not changed."
        ),
        from_email=settings.DEFAULT_FROM_EMAIL,
        recipient_list=[reset_password_token.user.email],
    )