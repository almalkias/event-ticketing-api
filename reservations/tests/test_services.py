import datetime

import pytest
from django.utils import timezone

from accounts.tests.factories import UserFactory
from events.tests.factories import TicketTypeFactory
from reservations.models import Reservation, ReservationStatus
from reservations.services import ReservationError, reserve_tickets, tickets_left
from reservations.tests.factories import ReservationFactory

pytestmark = pytest.mark.django_db


def test_active_reservations_reduce_tickets_left():
    ticket_type = TicketTypeFactory(quantity=10)
    ReservationFactory(ticket_type=ticket_type, quantity=2)
    ReservationFactory(
        ticket_type=ticket_type, quantity=3, status=ReservationStatus.CONFIRMED
    )

    assert tickets_left(ticket_type) == 5


def test_expired_and_cancelled_reservations_free_their_tickets():
    ticket_type = TicketTypeFactory(quantity=10)
    ReservationFactory(
        ticket_type=ticket_type,
        expires_at=timezone.now() - datetime.timedelta(seconds=1),
    )
    ReservationFactory(ticket_type=ticket_type, status=ReservationStatus.CANCELLED)

    assert tickets_left(ticket_type) == 10


def test_can_reserve_the_last_tickets():
    ticket_type = TicketTypeFactory(quantity=2)

    reservation = reserve_tickets(
        user=UserFactory(), ticket_type=ticket_type, quantity=2
    )

    assert reservation.unit_price == ticket_type.price
    assert tickets_left(ticket_type) == 0


def test_cannot_reserve_more_than_tickets_left():
    ticket_type = TicketTypeFactory(quantity=2)

    with pytest.raises(ReservationError):
        reserve_tickets(user=UserFactory(), ticket_type=ticket_type, quantity=3)

    assert Reservation.objects.count() == 0
