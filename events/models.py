import uuid

from django.db import models
from django.db.models.functions import Lower
from django.utils.translation import gettext_lazy as _

from core.constraints import not_blank


class EventStatus(models.TextChoices):
    DRAFT = "draft", _("Draft")
    PUBLISHED = "published", _("Published")
    CANCELLED = "cancelled", _("Cancelled")


class Event(models.Model):
    public_id = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    organization = models.ForeignKey(
        "organizations.Organization",
        on_delete=models.PROTECT,
        related_name="events",
    )
    title = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    venue = models.CharField(max_length=200)
    city = models.CharField(max_length=100)
    starts_at = models.DateTimeField()
    ends_at = models.DateTimeField()
    status = models.CharField(
        max_length=20,
        choices=EventStatus.choices,
        default=EventStatus.DRAFT,
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [
            not_blank("title", _("Event title cannot be blank.")),
            models.CheckConstraint(
                condition=models.Q(ends_at__gt=models.F("starts_at")),
                name="event_ends_after_start",
                violation_error_message=_("Event must end after it starts."),
            ),
            models.CheckConstraint(
                condition=models.Q(status__in=EventStatus.values),
                name="event_status_valid",
                violation_error_message=_("Invalid event status."),
            ),
        ]

    def __str__(self):
        return self.title


class TicketType(models.Model):
    public_id = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    event = models.ForeignKey(
        Event,
        on_delete=models.CASCADE,
        related_name="ticket_types",
    )
    name = models.CharField(max_length=100)
    price = models.DecimalField(max_digits=10, decimal_places=2)
    quantity = models.PositiveIntegerField()
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [
            not_blank("name", _("Ticket type name cannot be blank.")),
            models.CheckConstraint(
                condition=models.Q(price__gte=0),
                name="ticket_type_price_not_negative",
                violation_error_message=_("Price cannot be negative."),
            ),
            models.CheckConstraint(
                condition=models.Q(quantity__gte=1),
                name="ticket_type_quantity_at_least_one",
                violation_error_message=_("Quantity must be at least 1."),
            ),
            models.UniqueConstraint(
                Lower("name"),
                "event",
                name="ticket_type_unique_name_per_event",
                violation_error_message=_(
                    "This event already has a ticket type with this name."
                ),
            ),
        ]

    def __str__(self):
        return f"{self.name} ({self.event})"
