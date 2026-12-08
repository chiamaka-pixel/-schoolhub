import base64

from rest_framework import serializers

from .models import School

MAX_LOGO_BYTES = 100 * 1024
ALLOWED_TYPES = {'image/png', 'image/jpeg', 'image/webp'}


class SchoolSerializer(serializers.ModelSerializer):
    # Upload field: the image is turned into text and kept in the database.
    logo = serializers.ImageField(write_only=True, required=False, allow_null=True)

    class Meta:
        model = School
        exclude = ['logo_data']

    def validate_logo(self, file):
        if file is None:
            return ''
        content_type = getattr(file, 'content_type', '')
        if content_type not in ALLOWED_TYPES:
            raise serializers.ValidationError('Use a PNG, JPG or WEBP image.')
        if file.size > MAX_LOGO_BYTES:
            raise serializers.ValidationError('Logo is too big. Keep it under 100 KB.')
        encoded = base64.b64encode(file.read()).decode('ascii')
        return f'data:{content_type};base64,{encoded}'

    def create(self, validated_data):
        validated_data.pop('logo', None)
        return super().create(validated_data)

    def update(self, instance, validated_data):
        if 'logo' in validated_data:
            instance.logo_data = validated_data.pop('logo') or ''
        return super().update(instance, validated_data)

    def to_representation(self, instance):
        data = super().to_representation(instance)
        data['logo'] = instance.logo_data or None
        return data