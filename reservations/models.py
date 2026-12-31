import datetime
import uuid

from django.conf import settings
from django.db import models
from django.utils import timezone
from django.utils.translation import gettext_lazy as _

HOLD_DURATION = datetime.timedelta(minutes=10)


def default_expires_at():
    return timezone.now() + HOLD_DURATION


class ReservationStatus(models.TextChoices):
    PENDING = "pending", _("Pending")
    CONFIRMED = "confirmed", _("Confirmed")
    CANCELLED = "cancelled", _("Cancelled")


class Reservation(models.Model):
    public_id = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="reservations",
    )
    event = models.ForeignKey(
        "events.Event",
        on_delete=models.PROTECT,
        related_name="reservations",
        null=True,
    )
    ticket_type = models.ForeignKey(
        "events.TicketType",
        on_delete=models.PROTECT,
        related_name="reservations",
    )
    quantity = models.PositiveIntegerField()
    unit_price = models.DecimalField(max_digits=10, decimal_places=2)
    status = models.CharField(
        max_length=20,
        choices=ReservationStatus.choices,
        default=ReservationStatus.PENDING,
    )
    expires_at = models.DateTimeField(default=default_expires_at)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=models.Q(quantity__gte=1),
                name="reservation_quantity_at_least_one",
                violation_error_message=_("Quantity must be at least 1."),
            ),
            models.CheckConstraint(
                condition=models.Q(unit_price__gte=0),
                name="reservation_unit_price_not_negative",
                violation_error_message=_("Price cannot be negative."),
            ),
            models.CheckConstraint(
                condition=models.Q(status__in=ReservationStatus.values),
                name="reservation_status_valid",
                violation_error_message=_("Invalid reservation status."),
            ),
        ]

    def __str__(self):
        return f"{self.quantity} × {self.ticket_type} ({self.status})"


class ReservationItem(models.Model):
    reservation = models.ForeignKey(
        Reservation,
        on_delete=models.CASCADE,
        related_name="items",
    )
    ticket_type = models.ForeignKey(
        "events.TicketType",
        on_delete=models.PROTECT,
        related_name="reservation_items",
    )
    quantity = models.PositiveIntegerField()
    unit_price = models.DecimalField(max_digits=10, decimal_places=2)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["reservation", "ticket_type"],
                name="reservation_item_unique_ticket_type",
                violation_error_message=_(
                    "This ticket type is already in the reservation."
                ),
            ),
            models.CheckConstraint(
                condition=models.Q(quantity__gte=1),
                name="reservation_item_quantity_at_least_one",
                violation_error_message=_("Quantity must be at least 1."),
            ),
            models.CheckConstraint(
                condition=models.Q(unit_price__gte=0),
                name="reservation_item_unit_price_not_negative",
                violation_error_message=_("Price cannot be negative."),
            ),
        ]

    def __str__(self):
        return f"{self.quantity} × {self.ticket_type}"
