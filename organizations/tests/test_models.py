import uuid

import pytest
from django.db import IntegrityError

from accounts.tests.factories import UserFactory
from organizations.models import MembershipRole
from organizations.tests.factories import MembershipFactory, OrganizationFactory


@pytest.mark.django_db
def test_public_id_is_generated_automatically():
    org = OrganizationFactory()

    assert isinstance(org.public_id, uuid.UUID)


@pytest.mark.django_db
def test_each_organization_gets_a_different_public_id():
    first = OrganizationFactory()
    second = OrganizationFactory()

    assert first.public_id != second.public_id


@pytest.mark.django_db
@pytest.mark.parametrize("blank_name", ["", "   ", "\t\n"])
def test_organization_name_cannot_be_blank(blank_name):
    with pytest.raises(IntegrityError):
        OrganizationFactory(name=blank_name)


@pytest.mark.django_db
def test_user_cannot_join_the_same_organization_twice():
    membership = MembershipFactory()

    with pytest.raises(IntegrityError):
        MembershipFactory(organization=membership.organization, user=membership.user)


@pytest.mark.django_db
def test_user_can_join_different_organizations():
    user = UserFactory()

    MembershipFactory(user=user)
    MembershipFactory(user=user)

    assert user.memberships.count() == 2


@pytest.mark.django_db
@pytest.mark.parametrize("invalid_role", ["", "superhero", "OWNER"])
def test_membership_rejects_invalid_role(invalid_role):
    with pytest.raises(IntegrityError):
        MembershipFactory(role=invalid_role)


@pytest.mark.django_db
@pytest.mark.parametrize("role", MembershipRole.values)
def test_membership_accepts_every_valid_role(role):
    membership = MembershipFactory(role=role)

    assert membership.role == role
