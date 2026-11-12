import uuid

import pytest

from organizations.tests.factories import OrganizationFactory


@pytest.mark.django_db
def test_public_id_is_generated_automatically():
    org = OrganizationFactory()

    assert isinstance(org.public_id, uuid.UUID)


@pytest.mark.django_db
def test_each_organization_gets_a_different_public_id():
    first = OrganizationFactory()
    second = OrganizationFactory()

    assert first.public_id != second.public_id
