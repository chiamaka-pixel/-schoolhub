from django.db.models import ProtectedError
from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import exception_handler


def custom_exception_handler(exc, context):
    """
    Turn a database 'protected' refusal into a clear message
    instead of a 500 crash.
    """
    if isinstance(exc, ProtectedError):
        return Response(
            {
                'detail': (
                    'This record is used by other records (for example invoices '
                    'or payments) and cannot be deleted.'
                )
            },
            status=status.HTTP_409_CONFLICT,
        )
    return exception_handler(exc, context)