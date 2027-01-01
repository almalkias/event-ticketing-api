import pytest
from django.urls import reverse

from accounts.tests.factories import UserFactory
from events.models import EventStatus
from events.tests.factories import EventFactory, TicketTypeFactory
from reservations.models import Reservation, ReservationStatus
from reservations.tests.factories import ReservationFactory, ReservationItemFactory

pytestmark = pytest.mark.django_db


def post_items(client, event, items):
    return client.post(
        reverse("reservations:reservation-list"),
        {
            "event": event.public_id,
            "items": [
                {"ticket_type": ticket_type.public_id, "quantity": quantity}
                for ticket_type, quantity in items
            ],
        },
        content_type="application/json",
    )


def post_reservation(client, ticket_type, quantity=2):
    return post_items(client, ticket_type.event, [(ticket_type, quantity)])


def test_create_reservation(client):
    user = UserFactory()
    client.force_login(user)
    ticket_type = TicketTypeFactory(event__status=EventStatus.PUBLISHED)

    response = post_reservation(client, ticket_type)

    assert response.status_code == 201
    reservation = Reservation.objects.get()
    assert reservation.user == user
    data = response.json()
    assert data["id"] == str(reservation.public_id)
    assert data["event"] == ticket_type.event.title
    assert data["items"] == [
        {"ticket_type": ticket_type.name, "quantity": 2, "unit_price": "100.00"}
    ]


def test_create_reservation_requires_login(client):
    ticket_type = TicketTypeFactory(event__status=EventStatus.PUBLISHED)

    response = post_reservation(client, ticket_type)

    assert response.status_code == 401


def test_create_reservation_rejects_zero_quantity(client):
    client.force_login(UserFactory())
    ticket_type = TicketTypeFactory(event__status=EventStatus.PUBLISHED)

    response = post_reservation(client, ticket_type, quantity=0)

    assert response.status_code == 400
    assert "quantity" in response.json()["items"]["0"]


def test_cannot_reserve_unpublished_event(client):
    client.force_login(UserFactory())
    ticket_type = TicketTypeFactory(event__status=EventStatus.DRAFT)

    response = post_reservation(client, ticket_type)

    assert response.status_code == 404


def test_create_reservation_returns_409_when_sold_out(client):
    client.force_login(UserFactory())
    ticket_type = TicketTypeFactory(event__status=EventStatus.PUBLISHED, quantity=1)

    response = post_reservation(client, ticket_type)

    assert response.status_code == 409
    assert (
        response.json()["detail"] == f"Not enough tickets left for {ticket_type.name}."
    )


def test_list_returns_only_my_reservations(client):
    user = UserFactory()
    client.force_login(user)
    mine = ReservationFactory(user=user)
    ReservationFactory()

    response = client.get(reverse("reservations:reservation-list"))

    assert response.status_code == 200
    ids = [item["id"] for item in response.json()]
    assert ids == [str(mine.public_id)]


def test_list_does_not_query_per_reservation(client, django_assert_num_queries):
    user = UserFactory()
    client.force_login(user)
    ReservationItemFactory.create_batch(5, reservation__user=user)

    # session, user, reservations, items, ticket types
    with django_assert_num_queries(5):
        response = client.get(reverse("reservations:reservation-list"))

    assert len(response.json()) == 5


@pytest.mark.parametrize(
    ("action", "expected_status"),
    [
        ("confirm", ReservationStatus.CONFIRMED),
        ("cancel", ReservationStatus.CANCELLED),
    ],
)
def test_reservation_action(client, action, expected_status):
    reservation = ReservationFactory()
    client.force_login(reservation.user)

    response = client.post(
        reverse(f"reservations:reservation-{action}", args=[reservation.public_id])
    )

    assert response.status_code == 200
    assert response.json()["status"] == expected_status
    reservation.refresh_from_db()
    assert reservation.status == expected_status


@pytest.mark.parametrize("action", ["confirm", "cancel"])
def test_action_on_another_users_reservation_returns_404(client, action):
    reservation = ReservationFactory()
    client.force_login(UserFactory())

    response = client.post(
        reverse(f"reservations:reservation-{action}", args=[reservation.public_id])
    )

    assert response.status_code == 404
    reservation.refresh_from_db()
    assert reservation.status == ReservationStatus.PENDING


@pytest.mark.parametrize("action", ["confirm", "cancel"])
def test_action_on_confirmed_reservation_returns_409(client, action):
    reservation = ReservationFactory(status=ReservationStatus.CONFIRMED)
    client.force_login(reservation.user)

    response = client.post(
        reverse(f"reservations:reservation-{action}", args=[reservation.public_id])
    )

    assert response.status_code == 409


@pytest.mark.parametrize("action", ["confirm", "cancel"])
def test_action_requires_login(client, action):
    reservation = ReservationFactory()

    response = client.post(
        reverse(f"reservations:reservation-{action}", args=[reservation.public_id])
    )

    assert response.status_code == 401


def test_reserve_several_ticket_types(client):
    client.force_login(UserFactory())
    event = EventFactory(status=EventStatus.PUBLISHED)
    vip = TicketTypeFactory(event=event)
    regular = TicketTypeFactory(event=event)

    response = post_items(client, event, [(vip, 2), (regular, 3)])

    assert response.status_code == 201
    quantities = {
        item["ticket_type"]: item["quantity"] for item in response.json()["items"]
    }
    assert quantities == {vip.name: 2, regular.name: 3}


def test_ticket_type_cannot_be_repeated(client):
    client.force_login(UserFactory())
    ticket_type = TicketTypeFactory(event__status=EventStatus.PUBLISHED)

    response = post_items(
        client, ticket_type.event, [(ticket_type, 1), (ticket_type, 2)]
    )

    assert response.status_code == 400
    assert "items" in response.json()


def test_items_cannot_be_empty(client):
    client.force_login(UserFactory())
    event = EventFactory(status=EventStatus.PUBLISHED)

    response = post_items(client, event, [])

    assert response.status_code == 400
    assert "items" in response.json()


def test_cannot_reserve_ticket_type_of_another_event(client):
    client.force_login(UserFactory())
    event = EventFactory(status=EventStatus.PUBLISHED)
    other_ticket_type = TicketTypeFactory(event__status=EventStatus.PUBLISHED)

    response = post_items(client, event, [(other_ticket_type, 1)])

    assert response.status_code == 404
