import secrets

from django.contrib.auth import get_user_model
from rest_framework import status
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.tokens import RefreshToken

User = get_user_model()


class AnonymousAuthView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        username = f"guest_{secrets.token_hex(6)}"
        user = User.objects.create_user(username=username)
        refresh = RefreshToken.for_user(user)
        return Response(
            {
                "user_id": user.id,
                "username": user.username,
                "access": str(refresh.access_token),
                "refresh": str(refresh),
            },
            status=status.HTTP_201_CREATED,
        )
