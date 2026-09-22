from rest_framework import viewsets
from .models import School
from .serializers import SchoolSerializer
from accounts.permissions import IsSchoolAdminOrReadOnly


class SchoolViewSet(viewsets.ModelViewSet):
    queryset = School.objects.all()
    serializer_class = SchoolSerializer
    permission_classes = [IsSchoolAdminOrReadOnly]