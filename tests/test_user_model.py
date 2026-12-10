from django.conf import settings
from django.contrib.auth import get_user_model


def test_custom_user_model_is_configured():
    assert settings.AUTH_USER_MODEL == "core.User"
    assert get_user_model()._meta.app_label == "core"
