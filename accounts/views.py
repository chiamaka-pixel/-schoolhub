from .throttles import LoginThrottle
from .authentication import token_is_expired
from rest_framework.authtoken.views import ObtainAuthToken
from rest_framework.response import Response
from axes.handlers.proxy import AxesProxyHandler
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.authtoken.models import Token
from .serializers import SchoolRegistrationSerializer


class RegisterSchoolView(APIView):
    permission_classes = [AllowAny]
    authentication_classes = []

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


class CurrentUserView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        user = request.user
        logo_url = None
        if user.school and user.school.logo:
            logo_url = request.build_absolute_uri(user.school.logo.url)

        return Response({
            'id': user.id,
            'username': user.username,
            'role': user.role,
            'school_id': user.school.id if user.school else None,
            'school_name': user.school.name if user.school else None,
            'school_logo': logo_url,
        })
class LockoutAwareLoginView(ObtainAuthToken):
    throttle_classes = [LoginThrottle]
    authentication_classes = []
    """Normal token login, but tells the user clearly when the account is locked."""

    def post(self, request, *args, **kwargs):
        credentials = {'username': request.data.get('username', '')}
        if not AxesProxyHandler.is_allowed(request._request, credentials):
            return Response(
                {
                    'detail': 'Too many failed attempts. Please wait 15 minutes, or reset your password.',
                    'code': 'locked',
                },
                status=429,
            )
        serializer = self.serializer_class(data=request.data, context={'request': request})
        serializer.is_valid(raise_exception=True)
        user = serializer.validated_data['user']
        token, created = Token.objects.get_or_create(user=user)
        if not created and token_is_expired(token):
            token.delete()
            token = Token.objects.create(user=user)
        return Response({'token': token.key})