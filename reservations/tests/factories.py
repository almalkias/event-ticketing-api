import factory

from accounts.tests.factories import UserFactory
from events.tests.factories import TicketTypeFactory
from reservations.models import Reservation, ReservationItem


class ReservationFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = Reservation

    user = factory.SubFactory(UserFactory)
    ticket_type = factory.SubFactory(TicketTypeFactory)
    event = factory.SelfAttribute("ticket_type.event")
    quantity = 1
    unit_price = factory.LazyAttribute(lambda r: r.ticket_type.price)


class ReservationItemFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = ReservationItem

    reservation = factory.SubFactory(
        ReservationFactory, ticket_type=factory.SelfAttribute("..ticket_type")
    )
    ticket_type = factory.SubFactory(TicketTypeFactory)
    quantity = 1
    unit_price = factory.LazyAttribute(lambda item: item.ticket_type.price)
