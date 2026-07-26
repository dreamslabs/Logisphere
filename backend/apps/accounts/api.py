from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView

from .serializers import CustomTokenObtainPairSerializer, UserMeSerializer


class JWTLoginView(TokenObtainPairView):
    serializer_class = CustomTokenObtainPairSerializer


class JWTRefreshView(TokenRefreshView):
    pass


class MeAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        return Response(UserMeSerializer(request.user).data)
