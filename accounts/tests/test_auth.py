import pytest
from django.urls import reverse
from rest_framework_simplejwt.tokens import AccessToken

from accounts.tests.factories import UserFactory
from organizations.tests.factories import MembershipFactory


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


@pytest.mark.django_db
def test_token_identifies_user_by_public_id(client):
    user = UserFactory(username="sara", password="pass1234")

    response = client.post(
        reverse("accounts:token-obtain"),
        {"username": "sara", "password": "pass1234"},
        content_type="application/json",
    )

    token = AccessToken(response.json()["access"])
    assert token["user_id"] == str(user.public_id)


@pytest.mark.django_db
def test_bearer_token_authenticates_api_requests(client):
    membership = MembershipFactory()
    token = AccessToken.for_user(membership.user)

    response = client.get(
        reverse(
            "events:organization-event-create",
            kwargs={"organization_id": membership.organization.public_id},
        ),
        HTTP_AUTHORIZATION=f"Bearer {token}",
    )

    assert response.status_code == 405
