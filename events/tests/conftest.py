import pytest

from organizations.models import MembershipRole
from organizations.tests.factories import MembershipFactory


@pytest.fixture
def login_as_member(client, db):
    """Create a member of `organization` with `role` and log them in on `client`."""

    def _login(organization, role=MembershipRole.STAFF):
        membership = MembershipFactory(organization=organization, role=role)
        client.force_login(membership.user)
        return membership.user

    return _login
