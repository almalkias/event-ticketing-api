import threading

import pytest
from django.db import connection

from accounts.tests.factories import UserFactory
from events.models import EventStatus
from events.tests.factories import TicketTypeFactory
from reservations.models import Reservation
from reservations.services import ReservationError, reserve_tickets


@pytest.mark.django_db(transaction=True)
def test_two_buyers_cannot_reserve_the_same_last_ticket():
    ticket_type = TicketTypeFactory(event__status=EventStatus.PUBLISHED, quantity=1)
    buyers = [UserFactory(), UserFactory()]
    start_together = threading.Barrier(2)

    def buy(user):
        try:
            connection.ensure_connection()
            start_together.wait(timeout=5)
            reserve_tickets(
                user=user, event=ticket_type.event, items=[(ticket_type, 1)]
            )
        except ReservationError:
            pass
        finally:
            connection.close()

    threads = [threading.Thread(target=buy, args=[user]) for user in buyers]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()

    assert Reservation.objects.count() == 1
