import uuid
from decimal import Decimal

import pytest
from django.urls import reverse

from events.models import EventStatus
from events.tests.factories import EventFactory, TicketTypeFactory


@pytest.mark.django_db
def test_event_list_uses_a_single_query(client, django_assert_num_queries):
    EventFactory.create_batch(5, status=EventStatus.PUBLISHED)

    with django_assert_num_queries(1):
        response = client.get(reverse("events:event-list"))

    assert response.status_code == 200
    assert len(response.json()) == 5


@pytest.mark.django_db
def test_event_list_shows_only_published_events(client):
    published = EventFactory(status=EventStatus.PUBLISHED)
    EventFactory(status=EventStatus.DRAFT)
    EventFactory(status=EventStatus.CANCELLED)

    response = client.get(reverse("events:event-list"))

    ids = [item["id"] for item in response.json()]
    assert ids == [str(published.public_id)]


@pytest.mark.django_db
def test_event_list_returns_only_public_fields(client):
    EventFactory(status=EventStatus.PUBLISHED)

    response = client.get(reverse("events:event-list"))

    assert set(response.json()[0]) == {
        "id",
        "title",
        "city",
        "starts_at",
        "organization",
    }


def detail_url(event_id):
    return reverse("events:event-detail", kwargs={"public_id": event_id})


@pytest.mark.django_db
def test_event_detail_returns_full_fields(client):
    event = EventFactory(status=EventStatus.PUBLISHED)

    response = client.get(detail_url(event.public_id))

    assert response.status_code == 200
    assert set(response.json()) == {
        "id",
        "title",
        "city",
        "starts_at",
        "organization",
        "description",
        "venue",
        "ends_at",
        "ticket_types",
    }


@pytest.mark.django_db
@pytest.mark.parametrize("status", [EventStatus.DRAFT, EventStatus.CANCELLED])
def test_unpublished_event_detail_returns_404(client, status):
    event = EventFactory(status=status)

    response = client.get(detail_url(event.public_id))

    assert response.status_code == 404


@pytest.mark.django_db
def test_unknown_event_returns_404(client):
    response = client.get(detail_url(uuid.uuid4()))

    assert response.status_code == 404


@pytest.mark.django_db
def test_event_detail_uses_two_queries(client, django_assert_num_queries):
    event = EventFactory(status=EventStatus.PUBLISHED)

    with django_assert_num_queries(2):
        client.get(detail_url(event.public_id))


@pytest.mark.django_db
def test_event_detail_lists_ticket_types_cheapest_first(client):
    event = EventFactory(status=EventStatus.PUBLISHED)
    TicketTypeFactory(event=event, name="VIP", price=Decimal("400.00"))
    TicketTypeFactory(event=event, name="Regular", price=Decimal("100.00"))

    response = client.get(detail_url(event.public_id))

    names = [ticket["name"] for ticket in response.json()["ticket_types"]]
    assert names == ["Regular", "VIP"]
