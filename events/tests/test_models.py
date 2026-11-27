import datetime

import pytest
from django.db import IntegrityError
from django.db.models import ProtectedError
from django.utils import timezone

from events.models import EventStatus
from events.tests.factories import EventFactory
from organizations.tests.factories import OrganizationFactory


@pytest.mark.django_db
def test_new_event_is_draft_by_default():
    event = EventFactory()

    assert event.status == EventStatus.DRAFT


@pytest.mark.django_db
@pytest.mark.parametrize("blank_title", ["", "   ", "\t\n"])
def test_event_title_cannot_be_blank(blank_title):
    with pytest.raises(IntegrityError):
        EventFactory(title=blank_title)


@pytest.mark.django_db
@pytest.mark.parametrize(
    "duration",
    [datetime.timedelta(0), datetime.timedelta(hours=-1)],
    ids=["same-time", "ends-before-start"],
)
def test_event_must_end_after_it_starts(duration):
    start = timezone.now()

    with pytest.raises(IntegrityError):
        EventFactory(starts_at=start, ends_at=start + duration)


@pytest.mark.django_db
@pytest.mark.parametrize("invalid_status", ["", "archived", "DRAFT"])
def test_event_rejects_invalid_status(invalid_status):
    with pytest.raises(IntegrityError):
        EventFactory(status=invalid_status)


@pytest.mark.django_db
@pytest.mark.parametrize("status", EventStatus.values)
def test_event_accepts_every_valid_status(status):
    event = EventFactory(status=status)

    assert event.status == status


@pytest.mark.django_db
def test_organization_with_events_cannot_be_deleted():
    event = EventFactory()
    with pytest.raises(ProtectedError):
        event.organization.delete()


@pytest.mark.django_db
def test_organization_without_events_can_be_deleted():
    organization = OrganizationFactory()

    organization.delete()

    assert organization.pk is None
