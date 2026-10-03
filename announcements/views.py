from rest_framework import viewsets
from .models import Announcement
from .serializers import AnnouncementSerializer
from accounts.permissions import IsSchoolAdminOrReadOnly
from accounts.utils import get_target_school


class AnnouncementViewSet(viewsets.ModelViewSet):
    serializer_class = AnnouncementSerializer
    permission_classes = [IsSchoolAdminOrReadOnly]

    def get_queryset(self):
        user = self.request.user
        if user.role == user.Role.SUPER_ADMIN:
            return Announcement.objects.all()
        return Announcement.objects.filter(school=user.school)

    def perform_create(self, serializer):
        school = get_target_school(self.request)
        serializer.save(school=school, created_by=self.request.user)