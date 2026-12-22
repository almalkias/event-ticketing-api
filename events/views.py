from django.db.models import Prefetch
from django.shortcuts import get_object_or_404
from rest_framework import status
from rest_framework.exceptions import APIException
from rest_framework.generics import (
    CreateAPIView,
    ListAPIView,
    RetrieveAPIView,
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
from organizations.permissions import IsOrganizationAdmin, IsOrganizationMember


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
    permission_classes = [IsAuthenticated, IsOrganizationMember]

    def perform_create(self, serializer):
        organization = get_object_or_404(
            Organization, public_id=self.kwargs["organization_id"]
        )
        serializer.save(organization=organization)


class EventPublishView(APIView):
    permission_classes = [IsAuthenticated, IsOrganizationAdmin]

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
    permission_classes = [IsAuthenticated, IsOrganizationAdmin]

    def post(self, request, organization_id, event_id):
        event = get_object_or_404(
            Event, organization__public_id=organization_id, public_id=event_id
        )
        try:
            cancel_event(event)
        except EventTransitionError as error:
            return Response({"detail": str(error)}, status=status.HTTP_409_CONFLICT)
        return Response(EventDetailSerializer(event).data)


class OrganizationEventDetailView(APIView):
    permission_classes = [IsAuthenticated, IsOrganizationMember]

    def get_event(self, organization_id, event_id):
        return get_object_or_404(
            Event, organization__public_id=organization_id, public_id=event_id
        )

    def get(self, request, organization_id, event_id):
        event = self.get_event(organization_id, event_id)
        return Response(EventWriteSerializer(event).data)

    def patch(self, request, organization_id, event_id):
        event = self.get_event(organization_id, event_id)
        serializer = EventWriteSerializer(event, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        try:
            ensure_event_is_editable(event)
        except EventTransitionError as error:
            raise Conflict(str(error)) from error
        serializer.save()
        return Response(serializer.data)
