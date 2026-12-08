from rest_framework import serializers
from accounts.models import User
from .models import Teacher


class TeacherSerializer(serializers.ModelSerializer):
    username = serializers.CharField(source='user.username', read_only=True)
    email = serializers.CharField(source='user.email', read_only=True)

    class Meta:
        model = Teacher
        fields = '__all__'
        # These can never be changed through this serializer.
        # school and user are set only by the create endpoint.
        read_only_fields = ['user', 'school']

    def to_representation(self, instance):
        data = super().to_representation(instance)
        request = self.context.get('request')
        viewer = getattr(request, 'user', None)
        if viewer is None or not viewer.is_authenticated:
            return data
        is_admin = viewer.role in (viewer.Role.SUPER_ADMIN, viewer.Role.SCHOOL_ADMIN)
        # Login name and email are only for admins and the teacher themselves.
        if not is_admin and instance.user_id != viewer.id:
            data.pop('username', None)
            data.pop('email', None)
        return data

class TeacherCreateSerializer(serializers.Serializer):
    username = serializers.CharField(max_length=150)
    email = serializers.EmailField()
    password = serializers.CharField(write_only=True, min_length=8)
    department = serializers.CharField(required=False, allow_blank=True)

    def create(self, validated_data):
        school = self.context['school']
        from django.db import transaction
        with transaction.atomic():
            user = User.objects.create_user(
                username=validated_data['username'],
                email=validated_data['email'],
                password=validated_data['password'],
                role=User.Role.TEACHER,
                school=school,
            )
            teacher = Teacher.objects.create(
                user=user,
                school=school,
                department=validated_data.get('department', ''),
            )
        return teacher