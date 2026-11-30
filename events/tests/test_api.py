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
