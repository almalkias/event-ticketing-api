import datetime

import factory
from django.utils import timezone

from events.models import Event
from organizations.tests.factories import OrganizationFactory


class EventFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = Event

    organization = factory.SubFactory(OrganizationFactory)
    title = factory.Sequence(lambda n: f"Event {n}")
    venue = "Riyadh Front Exhibition Center"
    city = "Riyadh"
    starts_at = factory.LazyFunction(
        lambda: timezone.now() + datetime.timedelta(days=30)
    )
    ends_at = factory.LazyAttribute(
        lambda event: event.starts_at + datetime.timedelta(hours=3)
    )
