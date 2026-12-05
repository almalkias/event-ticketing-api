from django.db.models import Prefetch
from django.shortcuts import get_object_or_404
from rest_framework.generics import CreateAPIView, ListAPIView, RetrieveAPIView
from rest_framework.permissions import IsAuthenticated

from events.models import Event, EventStatus, TicketType
from events.serializers import (
    EventCreateSerializer,
    EventDetailSerializer,
    EventSerializer,
)
from organizations.models import Organization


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


class EventCreateView(CreateAPIView):
    serializer_class = EventCreateSerializer
    # TODO(M5): only members of this organization
    permission_classes = [IsAuthenticated]

    def perform_create(self, serializer):
        organization = get_object_or_404(
            Organization, public_id=self.kwargs["organization_id"]
        )
        serializer.save(organization=organization)
