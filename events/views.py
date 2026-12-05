from django.db.models import Prefetch
from rest_framework.generics import ListAPIView, RetrieveAPIView

from events.models import Event, EventStatus, TicketType
from events.serializers import EventDetailSerializer, EventSerializer


class EventListView(ListAPIView):
    queryset = (
        Event.objects.filter(status=EventStatus.PUBLISHED)
        .select_related("organization")
        .order_by("starts_at")
    )
    serializer_class = EventSerializer


class EventDetailView(RetrieveAPIView):
    queryset = (
        Event.objects.filter(status=EventStatus.PUBLISHED)
        .select_related("organization")
        .prefetch_related(
            Prefetch("ticket_types", queryset=TicketType.objects.order_by("price"))
        )
    )
    serializer_class = EventDetailSerializer
    lookup_field = "public_id"
