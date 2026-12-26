from decimal import Decimal

import pytest
from django.db import IntegrityError
from django.utils import timezone

from reservations.models import HOLD_DURATION, ReservationStatus
from reservations.tests.factories import ReservationFactory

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
