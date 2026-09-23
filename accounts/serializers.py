from rest_framework import serializers
from django.db import transaction
from schools.models import School
from .models import User


class SchoolRegistrationSerializer(serializers.Serializer):
    school_name = serializers.CharField(max_length=255)
    school_type = serializers.ChoiceField(choices=School.SchoolType.choices)
    admin_username = serializers.CharField(max_length=150)
    admin_email = serializers.EmailField()
    admin_password = serializers.CharField(write_only=True, min_length=8)

    def create(self, validated_data):
        with transaction.atomic():
            school = School.objects.create(
                name=validated_data['school_name'],
                school_type=validated_data['school_type'],
            )
            admin_user = User.objects.create_user(
                username=validated_data['admin_username'],
                email=validated_data['admin_email'],
                password=validated_data['admin_password'],
                role=User.Role.SCHOOL_ADMIN,
                school=school,
            )
        return {'school': school, 'admin_user': admin_user}