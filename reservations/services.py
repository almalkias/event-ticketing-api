from django.db import transaction
from django.db.models import Q, Sum
from django.utils import timezone
from django.utils.translation import gettext_lazy as _

from events.models import Event, EventStatus
from reservations.models import (
    Reservation,
    ReservationItem,
    ReservationStatus,
    default_expires_at,
)

MAX_TICKETS_PER_USER = 5


class ReservationError(Exception):
    pass


def tickets_left(ticket_type):
    taken = ticket_type.reservation_items.filter(
        Q(reservation__status=ReservationStatus.CONFIRMED)
        | Q(
            reservation__status=ReservationStatus.PENDING,
            reservation__expires_at__gt=timezone.now(),
        )
    ).aggregate(total=Sum("quantity", default=0))["total"]
    return ticket_type.quantity - taken


@transaction.atomic
def reserve_tickets(*, user, event, items):
    """Reserve `items`, a list of (ticket_type, quantity), for one event."""
    # 1. Lock the event
    event = Event.objects.select_for_update().get(pk=event.pk)

    # 2. Is the event open?
    if event.status != EventStatus.PUBLISHED:
        raise ReservationError(_("This event is not open for reservations."))
    if event.starts_at <= timezone.now():
        raise ReservationError(_("This event has already started."))

    # 3. Is the user within the limit?
    bought = ReservationItem.objects.filter(
        reservation__user=user,
        reservation__event=event,
        reservation__status=ReservationStatus.CONFIRMED,
    ).aggregate(total=Sum("quantity", default=0))["total"]
    requested = sum(quantity for _ticket_type, quantity in items)
    if bought + requested > MAX_TICKETS_PER_USER:
        raise ReservationError(_("You have reached the ticket limit."))

    # 4. Replace the old hold, if there is one
    expires_at = default_expires_at()
    old_hold = event.reservations.filter(
        user=user, status=ReservationStatus.PENDING, expires_at__gt=timezone.now()
    ).first()
    if old_hold:
        old_hold.status = ReservationStatus.CANCELLED
        old_hold.save(update_fields=["status", "updated_at"])
        expires_at = old_hold.expires_at

    # 5. Create the reservation
    reservation = Reservation.objects.create(
        user=user,
        event=event,
        expires_at=expires_at,
    )

    # 6. Add each ticket type, if there are enough tickets
    for ticket_type, quantity in items:
        ticket_type = event.ticket_types.get(pk=ticket_type.pk)
        if quantity > tickets_left(ticket_type):
            raise ReservationError(
                _("Not enough tickets left for %(name)s.") % {"name": ticket_type.name}
            )
        reservation.items.create(
            ticket_type=ticket_type,
            quantity=quantity,
            unit_price=ticket_type.price,
        )
    return reservation


@transaction.atomic
def confirm_reservation(*, reservation):
    # 1. Lock the event, then read the latest reservation
    Event.objects.select_for_update().get(pk=reservation.event_id)
    reservation = Reservation.objects.get(pk=reservation.pk)

    # 2. Can it still be confirmed?
    if reservation.status != ReservationStatus.PENDING:
        raise ReservationError(_("This reservation is not pending."))
    if reservation.expires_at <= timezone.now():
        raise ReservationError(_("This reservation has expired."))

    # 3. Confirm it
    reservation.status = ReservationStatus.CONFIRMED
    reservation.save(update_fields=["status", "updated_at"])
    return reservation


@transaction.atomic
def cancel_reservation(*, reservation):
    # 1. Lock the event, then read the latest reservation
    Event.objects.select_for_update().get(pk=reservation.event_id)
    reservation = Reservation.objects.get(pk=reservation.pk)

    # 2. Can it be cancelled?
    if reservation.status != ReservationStatus.PENDING:
        raise ReservationError(_("Only pending reservations can be cancelled."))

    # 3. Cancel it
    reservation.status = ReservationStatus.CANCELLED
    reservation.save(update_fields=["status", "updated_at"])
    return reservation
