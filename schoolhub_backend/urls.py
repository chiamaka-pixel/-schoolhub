from django.contrib import admin
from django.urls import path, include
from rest_framework.routers import DefaultRouter
from schools.views import SchoolViewSet
from academics.views import SubjectViewSet

router = DefaultRouter()
router.register('schools', SchoolViewSet)
router.register('subjects', SubjectViewSet)

urlpatterns = [
    path('admin/', admin.site.urls),
    path('api/', include(router.urls)),
]