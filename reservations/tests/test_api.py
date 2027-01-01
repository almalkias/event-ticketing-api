import pytest
from django.urls import reverse

from accounts.tests.factories import UserFactory
from events.models import EventStatus
from events.tests.factories import TicketTypeFactory
from reservations.models import Reservation, ReservationStatus
from reservations.tests.factories import ReservationFactory, ReservationItemFactory

pytestmark = pytest.mark.django_db


def post_reservation(client, ticket_type, quantity=2):
    return client.post(
        reverse("reservations:reservation-list"),
        {"ticket_type": ticket_type.public_id, "quantity": quantity},
        content_type="application/json",
    )


def test_create_reservation(client):
    user = UserFactory()
    client.force_login(user)
    ticket_type = TicketTypeFactory(event__status=EventStatus.PUBLISHED)

    response = post_reservation(client, ticket_type)

    assert response.status_code == 201
    reservation = Reservation.objects.get()
    assert reservation.user == user
    assert reservation.quantity == 2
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
    assert "quantity" in response.json()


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
    assert response.json()["detail"] == "Not enough tickets left."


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
