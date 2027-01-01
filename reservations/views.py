from django.shortcuts import get_object_or_404
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from events.models import Event, EventStatus
from reservations.serializers import (
    ReservationCreateSerializer,
    ReservationSerializer,
)
from reservations.services import (
    ReservationError,
    cancel_reservation,
    confirm_reservation,
    reserve_tickets,
)


class ReservationListCreateView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        reservations = (
            request.user.reservations.select_related("event")
            .prefetch_related("items__ticket_type")
            .order_by("-created_at")
        )
        return Response(ReservationSerializer(reservations, many=True).data)

    def post(self, request):
        serializer = ReservationCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        event = get_object_or_404(
            Event,
            public_id=serializer.validated_data["event"],
            status=EventStatus.PUBLISHED,
        )
        items = [
            (
                get_object_or_404(event.ticket_types, public_id=item["ticket_type"]),
                item["quantity"],
            )
            for item in serializer.validated_data["items"]
        ]
        try:
            reservation = reserve_tickets(user=request.user, event=event, items=items)
        except ReservationError as error:
            return Response({"detail": str(error)}, status=status.HTTP_409_CONFLICT)
        return Response(
            ReservationSerializer(reservation).data, status=status.HTTP_201_CREATED
        )


class ReservationConfirmView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, reservation_id):
        reservation = get_object_or_404(
            request.user.reservations, public_id=reservation_id
        )
        try:
            reservation = confirm_reservation(reservation=reservation)
        except ReservationError as error:
            return Response({"detail": str(error)}, status=status.HTTP_409_CONFLICT)
        return Response(ReservationSerializer(reservation).data)


class ReservationCancelView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, reservation_id):
        reservation = get_object_or_404(
            request.user.reservations, public_id=reservation_id
        )
        try:
            reservation = cancel_reservation(reservation=reservation)
        except ReservationError as error:
            return Response({"detail": str(error)}, status=status.HTTP_409_CONFLICT)
        return Response(ReservationSerializer(reservation).data)
