from django.contrib.auth.backends import ModelBackend
from django.contrib.auth.models import User


class EmailOrUsernameBackend(ModelBackend):
    """Allow login with email OR username, both case-insensitive."""
    def authenticate(self, request, username=None, password=None, **kwargs):
        if not username or not password:
            return None

        # 1. Try as email (case-insensitive)
        try:
            user = User.objects.get(email__iexact=username)
        except User.DoesNotExist:
            user = None
        except User.MultipleObjectsReturned:
            user = None

        # 2. Try as username (case-insensitive)
        if user is None:
            try:
                user = User.objects.get(username__iexact=username)
            except User.DoesNotExist:
                return None

        if user.check_password(password) and self.user_can_authenticate(user):
            return user
        return None