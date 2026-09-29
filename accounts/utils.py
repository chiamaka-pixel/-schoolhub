from rest_framework.exceptions import ValidationError
from schools.models import School


def get_target_school(request):
    user = request.user
    if user.role == user.Role.SUPER_ADMIN:
        school_id = request.data.get('school_id')
        if not school_id:
            raise ValidationError({'school_id': 'This field is required for Super Admin.'})
        try:
            return School.objects.get(id=school_id)
        except School.DoesNotExist:
            raise ValidationError({'school_id': 'School not found.'})
    return user.school