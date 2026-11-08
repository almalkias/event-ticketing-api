import pytest
from django.contrib.auth import get_user_model

from accounts.models import User


def test_auth_user_model_is_custom_user():
    assert get_user_model() is User


@pytest.mark.django_db
def test_create_user_saves_to_database_with_hashed_password():
    user = User.objects.create_user(username="sara", password="s3cret-pass")

    saved = User.objects.get(pk=user.pk)
    assert saved.username == "sara"
    assert saved.password != "s3cret-pass"
    assert saved.check_password("s3cret-pass")
