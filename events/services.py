from django.utils import timezone
from django.utils.translation import gettext_lazy as _

from events.models import Event, EventStatus


class EventTransitionError(Exception):
    pass


def publish_event(event: Event) -> Event:
    if event.status != EventStatus.DRAFT:
        raise EventTransitionError(_("Only draft events can be published."))
    if event.starts_at <= timezone.now():
        raise EventTransitionError(_("Past events cannot be published."))
    if not event.ticket_types.exists():
        raise EventTransitionError(_("Add at least one ticket type before publishing."))

    event.status = EventStatus.PUBLISHED
    event.save(update_fields=["status", "updated_at"])
    return event


def cancel_event(event: Event) -> Event:
    if event.status != EventStatus.PUBLISHED:
        raise EventTransitionError(_("Only published events can be cancelled."))

    event.status = EventStatus.CANCELLED
    event.save(update_fields=["status", "updated_at"])
    return event


def ensure_event_is_editable(event: Event) -> None:
    if event.status == EventStatus.CANCELLED:
        raise EventTransitionError(_("Cancelled events cannot be edited."))
