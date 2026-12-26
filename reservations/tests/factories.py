import factory

from accounts.tests.factories import UserFactory
from events.tests.factories import TicketTypeFactory
from reservations.models import Reservation


class ReservationFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = Reservation

    user = factory.SubFactory(UserFactory)
    ticket_type = factory.SubFactory(TicketTypeFactory)
    quantity = 1
    unit_price = factory.LazyAttribute(lambda r: r.ticket_type.price)
