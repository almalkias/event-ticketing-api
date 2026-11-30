from rest_framework.generics import ListAPIView

from events.models import Event, EventStatus
from events.serializers import EventSerializer


class EventListView(ListAPIView):
    queryset = (
        Event.objects.filter(status=EventStatus.PUBLISHED)
        .select_related("organization")
        .order_by("starts_at")
    )
    serializer_class = EventSerializer
