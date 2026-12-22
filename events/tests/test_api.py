import datetime
import uuid
from decimal import Decimal

import pytest
from django.urls import reverse

from events.models import Event, EventStatus
from events.tests.factories import EventFactory, TicketTypeFactory
from organizations.models import MembershipRole
from organizations.tests.factories import MembershipFactory, OrganizationFactory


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
    return reverse("events:event-detail", kwargs={"event_id": event_id})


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


def create_url(organization_id):
    return reverse(
        "events:organization-event-create", kwargs={"organization_id": organization_id}
    )


VALID_EVENT = {
    "title": "Riyadh Book Fair",
    "venue": "Riyadh Front",
    "city": "Riyadh",
    "starts_at": "2027-02-01T18:00:00+03:00",
    "ends_at": "2027-02-01T23:00:00+03:00",
}


@pytest.mark.django_db
def test_create_event_requires_login(client):
    organization = OrganizationFactory()

    response = client.post(
        create_url(organization.public_id), VALID_EVENT, content_type="application/json"
    )

    assert response.status_code == 401


@pytest.mark.django_db
def test_create_event_saves_a_draft_in_the_url_organization(client):
    organization = OrganizationFactory()
    membership = MembershipFactory(organization=organization)
    client.force_login(membership.user)

    response = client.post(
        create_url(organization.public_id),
        {**VALID_EVENT, "status": "published"},
        content_type="application/json",
    )

    assert response.status_code == 201
    event = Event.objects.get(public_id=response.json()["id"])
    assert event.organization == organization
    assert event.status == EventStatus.DRAFT


@pytest.mark.django_db
def test_create_event_rejects_end_before_start(client):
    organization = OrganizationFactory()
    membership = MembershipFactory(organization=organization)
    client.force_login(membership.user)

    response = client.post(
        create_url(organization.public_id),
        {**VALID_EVENT, "ends_at": "2027-02-01T10:00:00+03:00"},
        content_type="application/json",
    )

    assert response.status_code == 400
    assert "ends_at" in response.json()
    assert not Event.objects.exists()


def publish_url(organization_id, event_id):
    return reverse(
        "events:event-publish",
        kwargs={"organization_id": organization_id, "event_id": event_id},
    )


def cancel_url(organization_id, event_id):
    return reverse(
        "events:event-cancel",
        kwargs={"organization_id": organization_id, "event_id": event_id},
    )


@pytest.mark.django_db
def test_publish_requires_login(client):
    event = EventFactory()

    response = client.post(publish_url(event.organization.public_id, event.public_id))

    assert response.status_code == 401


@pytest.mark.django_db
def test_publish_ready_draft_returns_the_published_event(client):
    event = EventFactory()
    TicketTypeFactory(event=event)
    user = MembershipFactory(
        organization=event.organization, role=MembershipRole.ADMIN
    ).user
    client.force_login(user)

    response = client.post(publish_url(event.organization.public_id, event.public_id))

    assert response.status_code == 200
    assert response.json()["id"] == str(event.public_id)
    event.refresh_from_db()
    assert event.status == EventStatus.PUBLISHED


@pytest.mark.django_db
def test_publish_without_ticket_types_returns_409_with_reason(client):
    event = EventFactory()
    user = MembershipFactory(
        organization=event.organization, role=MembershipRole.ADMIN
    ).user
    client.force_login(user)

    response = client.post(publish_url(event.organization.public_id, event.public_id))

    assert response.status_code == 409
    assert "ticket type" in response.json()["detail"]


@pytest.mark.django_db
def test_publish_unknown_event_returns_404(client):
    organization = OrganizationFactory()
    client.force_login(
        MembershipFactory(organization=organization, role=MembershipRole.ADMIN).user
    )
    response = client.post(publish_url(organization.public_id, uuid.uuid4()))

    assert response.status_code == 404


@pytest.mark.django_db
def test_cancel_published_event(client):
    event = EventFactory(status=EventStatus.PUBLISHED)
    user = MembershipFactory(
        organization=event.organization, role=MembershipRole.ADMIN
    ).user
    client.force_login(user)

    response = client.post(cancel_url(event.organization.public_id, event.public_id))

    assert response.status_code == 200
    event.refresh_from_db()
    assert event.status == EventStatus.CANCELLED


def organizer_detail_url(organization_id, event_id):
    return reverse(
        "events:organization-event-detail",
        kwargs={"organization_id": organization_id, "event_id": event_id},
    )


@pytest.mark.django_db
def test_organizer_can_see_a_draft(client):
    event = EventFactory()
    user = MembershipFactory(organization=event.organization).user
    client.force_login(user)

    response = client.get(
        organizer_detail_url(event.organization.public_id, event.public_id)
    )

    assert response.status_code == 200
    assert response.json()["status"] == EventStatus.DRAFT


@pytest.mark.django_db
def test_event_from_another_organization_returns_404(client):
    event = EventFactory()
    other_organization = OrganizationFactory()
    client.force_login(MembershipFactory(organization=other_organization).user)

    response = client.get(
        organizer_detail_url(other_organization.public_id, event.public_id)
    )

    assert response.status_code == 404


@pytest.mark.django_db
def test_publish_event_from_another_organization_returns_404(client):
    event = EventFactory()
    TicketTypeFactory(event=event)
    other_organization = OrganizationFactory()
    client.force_login(
        MembershipFactory(
            organization=other_organization, role=MembershipRole.ADMIN
        ).user
    )

    response = client.post(publish_url(other_organization.public_id, event.public_id))

    assert response.status_code == 404
    event.refresh_from_db()
    assert event.status == EventStatus.DRAFT


@pytest.mark.django_db
def test_patch_changes_only_the_sent_fields(client):
    event = EventFactory(title="Old title", city="Riyadh")
    user = MembershipFactory(organization=event.organization).user
    client.force_login(user)

    response = client.patch(
        organizer_detail_url(event.organization.public_id, event.public_id),
        {"title": "New title"},
        content_type="application/json",
    )

    assert response.status_code == 200
    event.refresh_from_db()
    assert event.title == "New title"
    assert event.city == "Riyadh"


@pytest.mark.django_db
def test_patch_rejects_end_before_current_start(client):
    event = EventFactory()
    user = MembershipFactory(organization=event.organization).user
    client.force_login(user)

    response = client.patch(
        organizer_detail_url(event.organization.public_id, event.public_id),
        {"ends_at": (event.starts_at - datetime.timedelta(hours=1)).isoformat()},
        content_type="application/json",
    )

    assert response.status_code == 400
    assert "ends_at" in response.json()


@pytest.mark.django_db
def test_cancelled_event_cannot_be_edited(client):
    event = EventFactory(status=EventStatus.CANCELLED, title="Old title")
    user = MembershipFactory(organization=event.organization).user
    client.force_login(user)

    response = client.patch(
        organizer_detail_url(event.organization.public_id, event.public_id),
        {"title": "New title"},
        content_type="application/json",
    )

    assert response.status_code == 409
    event.refresh_from_db()
    assert event.title == "Old title"


@pytest.mark.django_db
@pytest.mark.parametrize(
    ("method", "url_name", "with_event"),
    [
        ("post", "events:organization-event-create", False),
        ("get", "events:organization-event-detail", True),
        ("patch", "events:organization-event-detail", True),
        ("post", "events:event-publish", True),
        ("post", "events:event-cancel", True),
    ],
)
def test_non_member_gets_404_on_organizer_endpoints(
    client, method, url_name, with_event
):
    event = EventFactory()
    kwargs = {"organization_id": event.organization.public_id}
    if with_event:
        kwargs["event_id"] = event.public_id
    client.force_login(MembershipFactory().user)  # member of a *different* org

    response = getattr(client, method)(
        reverse(url_name, kwargs=kwargs), {}, content_type="application/json"
    )

    assert response.status_code == 404


@pytest.mark.django_db
@pytest.mark.parametrize(
    ("role", "expected_status"),
    [
        (MembershipRole.OWNER, 200),
        (MembershipRole.ADMIN, 200),
        (MembershipRole.STAFF, 403),
    ],
)
def test_publish_requires_owner_or_admin(client, role, expected_status):
    event = EventFactory()
    TicketTypeFactory(event=event)
    client.force_login(
        MembershipFactory(organization=event.organization, role=role).user
    )

    response = client.post(publish_url(event.organization.public_id, event.public_id))

    assert response.status_code == expected_status


@pytest.mark.django_db
@pytest.mark.parametrize(
    ("role", "expected_status"),
    [
        (MembershipRole.OWNER, 200),
        (MembershipRole.ADMIN, 200),
        (MembershipRole.STAFF, 403),
    ],
)
def test_cancel_requires_owner_or_admin(client, role, expected_status):
    event = EventFactory(status=EventStatus.PUBLISHED)
    client.force_login(
        MembershipFactory(organization=event.organization, role=role).user
    )

    response = client.post(cancel_url(event.organization.public_id, event.public_id))

    assert response.status_code == expected_status
