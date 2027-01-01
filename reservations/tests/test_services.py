import datetime

import pytest
from django.utils import timezone

from accounts.tests.factories import UserFactory
from events.models import EventStatus
from events.tests.factories import EventFactory, TicketTypeFactory
from reservations.models import Reservation, ReservationStatus
from reservations.services import (
    ReservationError,
    cancel_reservation,
    confirm_reservation,
    reserve_tickets,
    tickets_left,
)
from reservations.tests.factories import ReservationFactory, ReservationItemFactory

pytestmark = pytest.mark.django_db


def reserve(user, ticket_type, quantity):
    return reserve_tickets(
        user=user, event=ticket_type.event, items=[(ticket_type, quantity)]
    )


def test_active_reservations_reduce_tickets_left():
    ticket_type = TicketTypeFactory(quantity=10)
    ReservationItemFactory(ticket_type=ticket_type, quantity=2)
    ReservationItemFactory(
        ticket_type=ticket_type,
        quantity=3,
        reservation__status=ReservationStatus.CONFIRMED,
    )

    assert tickets_left(ticket_type) == 5


def test_expired_and_cancelled_reservations_free_their_tickets():
    ticket_type = TicketTypeFactory(quantity=10)
    ReservationItemFactory(
        ticket_type=ticket_type,
        reservation__expires_at=timezone.now() - datetime.timedelta(seconds=1),
    )
    ReservationItemFactory(
        ticket_type=ticket_type, reservation__status=ReservationStatus.CANCELLED
    )

    assert tickets_left(ticket_type) == 10


def test_can_reserve_the_last_tickets():
    event = EventFactory(status=EventStatus.PUBLISHED)
    ticket_type = TicketTypeFactory(event=event, quantity=2)

    reserve(UserFactory(), ticket_type, 2)

    assert tickets_left(ticket_type) == 0


def test_cannot_reserve_more_than_tickets_left():
    ticket_type = TicketTypeFactory(event__status=EventStatus.PUBLISHED, quantity=2)

    with pytest.raises(ReservationError, match="Not enough tickets left"):
        reserve(UserFactory(), ticket_type, 3)

    assert Reservation.objects.count() == 0


@pytest.mark.parametrize("status", [EventStatus.DRAFT, EventStatus.CANCELLED])
def test_cannot_reserve_when_event_is_not_published(status):
    ticket_type = TicketTypeFactory(event__status=status)

    with pytest.raises(ReservationError, match="not open for reservations"):
        reserve(UserFactory(), ticket_type, 1)


def test_cannot_reserve_after_event_has_started():
    ticket_type = TicketTypeFactory(
        event__status=EventStatus.PUBLISHED,
        event__starts_at=timezone.now() - datetime.timedelta(minutes=1),
    )

    with pytest.raises(ReservationError, match="already started"):
        reserve(UserFactory(), ticket_type, 1)


def test_new_reservation_replaces_old_hold_and_keeps_its_time():
    # Arrange: a user with a hold of 2
    user = UserFactory()
    ticket_type = TicketTypeFactory(event__status=EventStatus.PUBLISHED, quantity=10)
    old = reserve(user, ticket_type, 2)

    # Act: the same user asks for 3
    new = reserve(user, ticket_type, 3)

    # Assert
    old.refresh_from_db()
    assert old.status == ReservationStatus.CANCELLED
    assert new.expires_at == old.expires_at
    assert tickets_left(ticket_type) == 7


def test_failed_change_keeps_old_hold():
    # Arrange: only 2 tickets, and the user holds both
    user = UserFactory()
    ticket_type = TicketTypeFactory(event__status=EventStatus.PUBLISHED, quantity=2)
    old = reserve(user, ticket_type, 2)

    # Act: asks for 3, which isn't possible
    with pytest.raises(ReservationError, match="Not enough tickets left"):
        reserve(user, ticket_type, 3)

    # Assert: the old hold is still there
    old.refresh_from_db()
    assert old.status == ReservationStatus.PENDING


def test_cannot_reserve_more_than_the_limit():
    ticket_type = TicketTypeFactory(event__status=EventStatus.PUBLISHED)

    with pytest.raises(ReservationError, match="ticket limit"):
        reserve(UserFactory(), ticket_type, 6)


def test_bought_tickets_count_toward_the_limit():
    user = UserFactory()
    ticket_type = TicketTypeFactory(event__status=EventStatus.PUBLISHED)
    ReservationItemFactory(
        ticket_type=ticket_type,
        quantity=3,
        reservation__user=user,
        reservation__status=ReservationStatus.CONFIRMED,
    )

    with pytest.raises(ReservationError, match="ticket limit"):
        reserve(user, ticket_type, 3)

    assert reserve(user, ticket_type, 2)


def test_old_hold_does_not_count_toward_the_limit():
    user = UserFactory()
    ticket_type = TicketTypeFactory(event__status=EventStatus.PUBLISHED)
    reserve(user, ticket_type, 2)

    reservation = reserve(user, ticket_type, 5)

    assert reservation.items.get().quantity == 5


def test_confirm_reservation():
    reservation = ReservationFactory()

    confirm_reservation(reservation=reservation)

    reservation.refresh_from_db()
    assert reservation.status == ReservationStatus.CONFIRMED


def test_cannot_confirm_expired_reservation():
    reservation = ReservationFactory(
        expires_at=timezone.now() - datetime.timedelta(minutes=1)
    )

    with pytest.raises(ReservationError, match="expired"):
        confirm_reservation(reservation=reservation)

    reservation.refresh_from_db()
    assert reservation.status == ReservationStatus.PENDING


@pytest.mark.parametrize(
    "status", [ReservationStatus.CONFIRMED, ReservationStatus.CANCELLED]
)
def test_only_pending_reservation_can_be_confirmed(status):
    reservation = ReservationFactory(status=status)

    with pytest.raises(ReservationError, match="not pending"):
        confirm_reservation(reservation=reservation)


def test_cancel_reservation_releases_tickets():
    ticket_type = TicketTypeFactory(quantity=10)
    item = ReservationItemFactory(ticket_type=ticket_type, quantity=2)
    reservation = item.reservation
    assert tickets_left(ticket_type) == 8

    cancel_reservation(reservation=reservation)

    reservation.refresh_from_db()
    assert reservation.status == ReservationStatus.CANCELLED
    assert tickets_left(ticket_type) == 10


@pytest.mark.parametrize(
    "status", [ReservationStatus.CONFIRMED, ReservationStatus.CANCELLED]
)
def test_only_pending_reservation_can_be_cancelled(status):
    reservation = ReservationFactory(status=status)

    with pytest.raises(ReservationError, match="Only pending"):
        cancel_reservation(reservation=reservation)


def test_reserve_tickets_saves_event_and_item():
    ticket_type = TicketTypeFactory(event__status=EventStatus.PUBLISHED)

    reservation = reserve(UserFactory(), ticket_type, 2)

    assert reservation.event == ticket_type.event
    item = reservation.items.get()
    assert item.ticket_type == ticket_type
    assert item.quantity == 2
    assert item.unit_price == ticket_type.price


def test_limit_counts_all_ticket_types_of_the_event():
    user = UserFactory()
    event = EventFactory(status=EventStatus.PUBLISHED)
    vip = TicketTypeFactory(event=event)
    regular = TicketTypeFactory(event=event)
    ReservationItemFactory(
        ticket_type=vip,
        quantity=3,
        reservation__user=user,
        reservation__status=ReservationStatus.CONFIRMED,
    )

    with pytest.raises(ReservationError, match="ticket limit"):
        reserve(user, regular, 3)


def test_user_has_one_hold_per_event():
    user = UserFactory()
    event = EventFactory(status=EventStatus.PUBLISHED)
    vip = TicketTypeFactory(event=event)
    regular = TicketTypeFactory(event=event)
    old = reserve(user, vip, 2)

    reserve(user, regular, 1)

    old.refresh_from_db()
    assert old.status == ReservationStatus.CANCELLED


def test_cannot_confirm_reservation_cancelled_in_another_tab():
    reservation = ReservationFactory()
    old_copy = Reservation.objects.get(pk=reservation.pk)
    cancel_reservation(reservation=reservation)

    with pytest.raises(ReservationError, match="not pending"):
        confirm_reservation(reservation=old_copy)


def test_cannot_cancel_reservation_confirmed_in_another_tab():
    reservation = ReservationFactory()
    old_copy = Reservation.objects.get(pk=reservation.pk)
    confirm_reservation(reservation=reservation)

    with pytest.raises(ReservationError, match="Only pending"):
        cancel_reservation(reservation=old_copy)


def test_reserve_several_ticket_types():
    event = EventFactory(status=EventStatus.PUBLISHED)
    vip = TicketTypeFactory(event=event, quantity=10)
    regular = TicketTypeFactory(event=event, quantity=10)

    reservation = reserve_tickets(
        user=UserFactory(), event=event, items=[(vip, 2), (regular, 3)]
    )

    assert reservation.items.count() == 2
    assert tickets_left(vip) == 8
    assert tickets_left(regular) == 7


def test_limit_counts_all_requested_ticket_types():
    event = EventFactory(status=EventStatus.PUBLISHED)
    vip = TicketTypeFactory(event=event)
    regular = TicketTypeFactory(event=event)

    with pytest.raises(ReservationError, match="ticket limit"):
        reserve_tickets(user=UserFactory(), event=event, items=[(vip, 3), (regular, 3)])


def test_nothing_is_reserved_if_one_ticket_type_is_sold_out():
    event = EventFactory(status=EventStatus.PUBLISHED)
    vip = TicketTypeFactory(event=event, quantity=10)
    regular = TicketTypeFactory(event=event, quantity=1)

    with pytest.raises(ReservationError, match="Not enough tickets left"):
        reserve_tickets(user=UserFactory(), event=event, items=[(vip, 2), (regular, 2)])

    assert Reservation.objects.count() == 0
    assert tickets_left(vip) == 10
