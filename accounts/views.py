from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import AllowAny
from rest_framework.authtoken.models import Token
from .serializers import SchoolRegistrationSerializer


class RegisterSchoolView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = SchoolRegistrationSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        result = serializer.save()

        admin_user = result['admin_user']
        token, created = Token.objects.get_or_create(user=admin_user)

        return Response({
            'message': 'School registered successfully.',
            'school_id': result['school'].id,
            'school_name': result['school'].name,
            'token': token.key,
        }, status=201)