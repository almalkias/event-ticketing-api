from decimal import Decimal

import pytest
from django.db import IntegrityError
from django.utils import timezone

from reservations.models import HOLD_DURATION, ReservationStatus
from reservations.tests.factories import ReservationFactory, ReservationItemFactory

pytestmark = pytest.mark.django_db


def test_new_reservation_is_pending():
    assert ReservationFactory().status == ReservationStatus.PENDING


def test_new_reservation_is_held_for_hold_duration():
    before = timezone.now()
    reservation = ReservationFactory()
    after = timezone.now()

    assert before + HOLD_DURATION <= reservation.expires_at <= after + HOLD_DURATION


def test_quantity_must_be_at_least_one():
    with pytest.raises(IntegrityError, match="reservation_quantity_at_least_one"):
        ReservationFactory(quantity=0)


def test_unit_price_cannot_be_negative():
    with pytest.raises(IntegrityError, match="reservation_unit_price_not_negative"):
        ReservationFactory(unit_price=Decimal("-0.01"))


def test_unit_price_can_be_zero():
    assert ReservationFactory(unit_price=Decimal(0)).unit_price == 0


@pytest.mark.parametrize("invalid_status", ["", "expired", "PENDING"])
def test_invalid_status_is_rejected(invalid_status):
    with pytest.raises(IntegrityError, match="reservation_status_valid"):
        ReservationFactory(status=invalid_status)


def test_item_quantity_must_be_at_least_one():
    with pytest.raises(IntegrityError, match="reservation_item_quantity_at_least_one"):
        ReservationItemFactory(quantity=0)


def test_item_unit_price_cannot_be_negative():
    with pytest.raises(
        IntegrityError, match="reservation_item_unit_price_not_negative"
    ):
        ReservationItemFactory(unit_price=Decimal("-0.01"))


def test_ticket_type_appears_once_per_reservation():
    item = ReservationItemFactory()

    with pytest.raises(IntegrityError, match="reservation_item_unique_ticket_type"):
        ReservationItemFactory(
            reservation=item.reservation, ticket_type=item.ticket_type
        )
