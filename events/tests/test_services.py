import datetime

import pytest
from django.utils import timezone

from events.models import EventStatus
from events.services import EventTransitionError, cancel_event, publish_event
from events.tests.factories import EventFactory, TicketTypeFactory


@pytest.mark.django_db
def test_publish_event_publishes_a_ready_draft():
    event = EventFactory()
    TicketTypeFactory(event=event)

    publish_event(event)

    event.refresh_from_db()
    assert event.status == EventStatus.PUBLISHED


@pytest.mark.django_db
def test_cannot_publish_event_without_ticket_types():
    event = EventFactory()

    with pytest.raises(EventTransitionError):
        publish_event(event)


@pytest.mark.django_db
def test_cannot_publish_past_event():
    start = timezone.now() - datetime.timedelta(days=1)
    event = EventFactory(starts_at=start, ends_at=start + datetime.timedelta(hours=2))
    TicketTypeFactory(event=event)

    with pytest.raises(EventTransitionError):
        publish_event(event)


@pytest.mark.django_db
@pytest.mark.parametrize("status", [EventStatus.PUBLISHED, EventStatus.CANCELLED])
def test_only_drafts_can_be_published(status):
    event = EventFactory(status=status)
    TicketTypeFactory(event=event)

    with pytest.raises(EventTransitionError):
        publish_event(event)


@pytest.mark.django_db
def test_cancel_event_cancels_a_published_event():
    event = EventFactory(status=EventStatus.PUBLISHED)

    cancel_event(event)

    event.refresh_from_db()
    assert event.status == EventStatus.CANCELLED


@pytest.mark.django_db
@pytest.mark.parametrize("status", [EventStatus.DRAFT, EventStatus.CANCELLED])
def test_only_published_events_can_be_cancelled(status):
    event = EventFactory(status=status)

    with pytest.raises(EventTransitionError):
        cancel_event(event)
