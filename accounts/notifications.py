from rest_framework.exceptions import NotFound
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import Notification


def notify(user, title, message='', link=''):
    """Create a notification for one user. Does nothing when there is no user."""
    if user is None:
        return None
    return Notification.objects.create(
        user=user, title=str(title)[:120], message=str(message)[:300], link=str(link)[:200],
    )


def _row(n):
    return {
        'id': n.id,
        'title': n.title,
        'message': n.message,
        'link': n.link,
        'is_read': n.is_read,
        'created_at': n.created_at.isoformat(),
    }


class NotificationListView(APIView):
    """The signed-in user's own latest notifications and their unread count."""
    permission_classes = [IsAuthenticated]

    def get(self, request):
        mine = Notification.objects.filter(user=request.user)
        return Response({
            'unread_count': mine.filter(is_read=False).count(),
            'results': [_row(n) for n in mine[:30]],
        })


class NotificationReadView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, pk):
        updated = Notification.objects.filter(pk=pk, user=request.user).update(is_read=True)
        if not updated:
            raise NotFound('Notification not found.')
        return Response({'ok': True})


class NotificationReadAllView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        Notification.objects.filter(user=request.user, is_read=False).update(is_read=True)
        return Response({'ok': True})