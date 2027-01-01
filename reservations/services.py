from django.db import transaction
from django.db.models import Q, Sum
from django.utils import timezone
from django.utils.translation import gettext_lazy as _

from events.models import EventStatus, TicketType
from reservations.models import Reservation, ReservationStatus, default_expires_at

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
def reserve_tickets(*, user, ticket_type, quantity):
    # 1. Lock
    ticket_type = TicketType.objects.select_for_update().get(pk=ticket_type.pk)

    # 2. Is the event open?
    event = ticket_type.event
    if event.status != EventStatus.PUBLISHED:
        raise ReservationError(_("This event is not open for reservations."))
    if event.starts_at <= timezone.now():
        raise ReservationError(_("This event has already started."))

    # 3. Is the user within the limit?
    bought = ticket_type.reservations.filter(
        user=user, status=ReservationStatus.CONFIRMED
    ).aggregate(total=Sum("quantity", default=0))["total"]
    if bought + quantity > MAX_TICKETS_PER_USER:
        raise ReservationError(_("You have reached the ticket limit."))

    # 4. Replace the old hold, if there is one
    expires_at = default_expires_at()
    old_hold = ticket_type.reservations.filter(
        user=user, status=ReservationStatus.PENDING, expires_at__gt=timezone.now()
    ).first()
    if old_hold:
        old_hold.status = ReservationStatus.CANCELLED
        old_hold.save(update_fields=["status", "updated_at"])
        expires_at = old_hold.expires_at

    # 5. Are there enough tickets?
    if quantity > tickets_left(ticket_type):
        raise ReservationError(_("Not enough tickets left."))

    # 6. Create the reservation
    reservation = Reservation.objects.create(
        user=user,
        event=event,
        ticket_type=ticket_type,
        quantity=quantity,
        unit_price=ticket_type.price,
        expires_at=expires_at,
    )
    reservation.items.create(
        ticket_type=ticket_type,
        quantity=quantity,
        unit_price=ticket_type.price,
    )
    return reservation


@transaction.atomic
def confirm_reservation(*, reservation):
    # 1. Lock the ticket type, then read the latest reservation
    TicketType.objects.select_for_update().get(pk=reservation.ticket_type_id)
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
    # 1. Lock the ticket type, then read the latest reservation
    TicketType.objects.select_for_update().get(pk=reservation.ticket_type_id)
    reservation = Reservation.objects.get(pk=reservation.pk)

    # 2. Can it be cancelled?
    if reservation.status != ReservationStatus.PENDING:
        raise ReservationError(_("Only pending reservations can be cancelled."))

    # 3. Cancel it
    reservation.status = ReservationStatus.CANCELLED
    reservation.save(update_fields=["status", "updated_at"])
    return reservation
