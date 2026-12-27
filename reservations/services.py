from django.db import transaction
from django.db.models import Q, Sum
from django.utils import timezone
from django.utils.translation import gettext_lazy as _

from events.models import EventStatus, TicketType
from reservations.models import Reservation, ReservationStatus


class ReservationError(Exception):
    pass


def tickets_left(ticket_type):
    taken = ticket_type.reservations.filter(
        Q(status=ReservationStatus.CONFIRMED)
        | Q(status=ReservationStatus.PENDING, expires_at__gt=timezone.now())
    ).aggregate(total=Sum("quantity", default=0))["total"]
    return ticket_type.quantity - taken


@transaction.atomic
def reserve_tickets(*, user, ticket_type, quantity):
    ticket_type = TicketType.objects.select_for_update().get(pk=ticket_type.pk)

    event = ticket_type.event
    if event.status != EventStatus.PUBLISHED:
        raise ReservationError(_("This event is not open for reservations."))
    if event.starts_at <= timezone.now():
        raise ReservationError(_("This event has already started."))
    if quantity > tickets_left(ticket_type):
        raise ReservationError(_("Not enough tickets left."))

    return Reservation.objects.create(
        user=user,
        ticket_type=ticket_type,
        quantity=quantity,
        unit_price=ticket_type.price,
    )
