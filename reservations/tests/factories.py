import factory

from accounts.tests.factories import UserFactory
from events.tests.factories import EventFactory, TicketTypeFactory
from reservations.models import Reservation, ReservationItem


class ReservationFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = Reservation

    user = factory.SubFactory(UserFactory)
    event = factory.SubFactory(EventFactory)


class ReservationItemFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = ReservationItem

    reservation = factory.SubFactory(
        ReservationFactory, event=factory.SelfAttribute("..ticket_type.event")
    )
    ticket_type = factory.SubFactory(TicketTypeFactory)
    quantity = 1
    unit_price = factory.LazyAttribute(lambda item: item.ticket_type.price)
