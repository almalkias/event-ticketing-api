import pytest
from django.urls import reverse

from accounts.tests.factories import UserFactory


@pytest.mark.django_db
def test_obtain_token_with_valid_credentials(client):
    UserFactory(username="sara", password="pass1234")

    response = client.post(
        reverse("accounts:token-obtain"),
        {"username": "sara", "password": "pass1234"},
        content_type="application/json",
    )

    assert response.status_code == 200
    assert {"access", "refresh"} <= set(response.json())


@pytest.mark.django_db
def test_obtain_token_with_wrong_password_returns_401(client):
    UserFactory(username="sara", password="pass1234")

    response = client.post(
        reverse("accounts:token-obtain"),
        {"username": "sara", "password": "wrong"},
        content_type="application/json",
    )

    assert response.status_code == 401
