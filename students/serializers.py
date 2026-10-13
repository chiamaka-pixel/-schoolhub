from rest_framework import serializers
from django.db import transaction
from accounts.models import User
from .models import Student


class StudentSerializer(serializers.ModelSerializer):
    username = serializers.CharField(source='user.username', read_only=True)
    email = serializers.CharField(source='user.email', read_only=True)

    class Meta:
        model = Student
        fields = '__all__'
        # These can never be changed through this serializer.
        # school, user and parent are set only by the create endpoints.
        read_only_fields = ['user', 'school', 'parent']


class StudentCreateSerializer(serializers.Serializer):
    username = serializers.CharField(max_length=150)
    email = serializers.EmailField()
    password = serializers.CharField(write_only=True, min_length=8)
    date_of_birth = serializers.DateField(required=False, allow_null=True)
    gender = serializers.CharField(required=False, allow_blank=True)
    guardian_name = serializers.CharField(required=False, allow_blank=True)
    guardian_contact = serializers.CharField(required=False, allow_blank=True)
    admission_date = serializers.DateField(required=False, allow_null=True)

    def create(self, validated_data):
        school = self.context['school']
        with transaction.atomic():
            user = User.objects.create_user(
                username=validated_data['username'],
                email=validated_data['email'],
                password=validated_data['password'],
                role=User.Role.STUDENT,
                school=school,
            )
            student = Student.objects.create(
                user=user,
                school=school,
                date_of_birth=validated_data.get('date_of_birth'),
                gender=validated_data.get('gender', ''),
                guardian_name=validated_data.get('guardian_name', ''),
                guardian_contact=validated_data.get('guardian_contact', ''),
                admission_date=validated_data.get('admission_date'),
            )
        return student


class ParentCreateSerializer(serializers.Serializer):
    username = serializers.CharField(max_length=150)
    email = serializers.EmailField()
    password = serializers.CharField(write_only=True, min_length=8)
    student_id = serializers.IntegerField()

    def create(self, validated_data):
        school = self.context['school']
        try:
            student = Student.objects.get(id=validated_data['student_id'], school=school)
        except Student.DoesNotExist:
            raise serializers.ValidationError({'student_id': 'Student not found in your school.'})

        with transaction.atomic():
            parent_user = User.objects.create_user(
                username=validated_data['username'],
                email=validated_data['email'],
                password=validated_data['password'],
                role=User.Role.PARENT,
                school=school,
            )
            student.parent = parent_user
            student.save()

        return parent_user