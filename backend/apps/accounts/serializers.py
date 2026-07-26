from rest_framework import serializers
from rest_framework_simplejwt.serializers import TokenObtainPairSerializer

from apps.accounts.models import User
from apps.tenants.utils import get_user_accessible_tenants


class CustomTokenObtainPairSerializer(TokenObtainPairSerializer):
    @classmethod
    def get_token(cls, user):
        token = super().get_token(user)
        token["role"] = user.role
        token["username"] = user.username
        return token

    def validate(self, attrs):
        data = super().validate(attrs)
        user = self.user
        tenants = list(get_user_accessible_tenants(user).values("id", "name", "slug"))
        data.update(
            {
                "user_id": user.pk,
                "username": user.username,
                "role": user.role,
                "role_label": user.get_role_display(),
                "tenants": tenants,
            }
        )
        return data


class UserMeSerializer(serializers.ModelSerializer):
    role_label = serializers.CharField(source="get_role_display", read_only=True)
    tenants = serializers.SerializerMethodField()

    class Meta:
        model = User
        fields = ["id", "username", "email", "role", "role_label", "tenants"]

    def get_tenants(self, obj):
        return list(get_user_accessible_tenants(obj).values("id", "name", "slug"))
