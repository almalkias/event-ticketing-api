from django.db.models import Prefetch
from django.shortcuts import get_object_or_404
from rest_framework import status
from rest_framework.exceptions import APIException
from rest_framework.generics import (
    CreateAPIView,
    ListAPIView,
    RetrieveAPIView,
    RetrieveUpdateAPIView,
)
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from events.models import Event, EventStatus, TicketType
from events.serializers import (
    EventDetailSerializer,
    EventSerializer,
    EventWriteSerializer,
)
from events.services import (
    EventTransitionError,
    cancel_event,
    ensure_event_is_editable,
    publish_event,
)
from organizations.models import Organization


class Conflict(APIException):
    status_code = status.HTTP_409_CONFLICT
    default_code = "conflict"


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
    lookup_url_kwarg = "event_id"


class EventCreateView(CreateAPIView):
    serializer_class = EventWriteSerializer
    # TODO(M5): only members of this organization
    permission_classes = [IsAuthenticated]

    def perform_create(self, serializer):
        organization = get_object_or_404(
            Organization, public_id=self.kwargs["organization_id"]
        )
        serializer.save(organization=organization)


class EventPublishView(APIView):
    # TODO(M5): only owners/admins of the event's organization
    permission_classes = [IsAuthenticated]

    def post(self, request, organization_id, event_id):
        event = get_object_or_404(
            Event, organization__public_id=organization_id, public_id=event_id
        )
        try:
            publish_event(event)
        except EventTransitionError as error:
            return Response({"detail": str(error)}, status=status.HTTP_409_CONFLICT)
        return Response(EventDetailSerializer(event).data)


class EventCancelView(APIView):
    # TODO(M5): only owners/admins of the event's organization
    permission_classes = [IsAuthenticated]

    def post(self, request, organization_id, event_id):
        event = get_object_or_404(
            Event, organization__public_id=organization_id, public_id=event_id
        )
        try:
            cancel_event(event)
        except EventTransitionError as error:
            return Response({"detail": str(error)}, status=status.HTTP_409_CONFLICT)
        return Response(EventDetailSerializer(event).data)


class OrganizationEventDetailView(RetrieveUpdateAPIView):
    serializer_class = EventWriteSerializer
    # TODO(M5): only members of this organization
    permission_classes = [IsAuthenticated]
    lookup_field = "public_id"
    lookup_url_kwarg = "event_id"
    http_method_names = ["get", "patch", "head", "options"]

    def get_queryset(self):
        return Event.objects.filter(
            organization__public_id=self.kwargs["organization_id"]
        )

    def perform_update(self, serializer):
        try:
            ensure_event_is_editable(serializer.instance)
        except EventTransitionError as error:
            raise Conflict(str(error)) from error
        serializer.save()
