import pytest
from django.urls import reverse

from events.models import EventStatus
from events.tests.factories import EventFactory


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
