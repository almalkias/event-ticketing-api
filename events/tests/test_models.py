import datetime
from decimal import Decimal

import pytest
from django.db import IntegrityError
from django.db.models import ProtectedError
from django.utils import timezone

from events.models import EventStatus, TicketType
from events.tests.factories import EventFactory, TicketTypeFactory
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


@pytest.mark.django_db
@pytest.mark.parametrize("blank_name", ["", "   "])
def test_ticket_type_name_cannot_be_blank(blank_name):
    with pytest.raises(IntegrityError):
        TicketTypeFactory(name=blank_name)


@pytest.mark.django_db
def test_ticket_type_price_cannot_be_negative():
    with pytest.raises(IntegrityError):
        TicketTypeFactory(price=Decimal("-0.01"))


@pytest.mark.django_db
def test_ticket_type_can_be_free():
    ticket_type = TicketTypeFactory(price=Decimal(0))

    assert ticket_type.price == 0


@pytest.mark.django_db
def test_ticket_type_quantity_must_be_at_least_one():
    with pytest.raises(IntegrityError):
        TicketTypeFactory(quantity=0)


@pytest.mark.django_db
def test_ticket_type_name_is_unique_per_event_ignoring_case():
    ticket_type = TicketTypeFactory(name="VIP")

    with pytest.raises(IntegrityError):
        TicketTypeFactory(event=ticket_type.event, name="vip")


@pytest.mark.django_db
def test_same_ticket_type_name_allowed_in_different_events():
    TicketTypeFactory(name="VIP")
    TicketTypeFactory(name="VIP")


@pytest.mark.django_db
def test_deleting_event_deletes_its_ticket_types():
    ticket_type = TicketTypeFactory()

    ticket_type.event.delete()

    assert not TicketType.objects.filter(pk=ticket_type.pk).exists()
