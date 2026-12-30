from django.shortcuts import get_object_or_404
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from events.models import EventStatus, TicketType
from reservations.serializers import (
    ReservationCreateSerializer,
    ReservationSerializer,
)
from reservations.services import ReservationError, reserve_tickets


class ReservationListCreateView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        reservations = request.user.reservations.select_related(
            "ticket_type__event"
        ).order_by("-created_at")
        return Response(ReservationSerializer(reservations, many=True).data)

    def post(self, request):
        serializer = ReservationCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        ticket_type = get_object_or_404(
            TicketType,
            public_id=serializer.validated_data["ticket_type"],
            event__status=EventStatus.PUBLISHED,
        )
        try:
            reservation = reserve_tickets(
                user=request.user,
                ticket_type=ticket_type,
                quantity=serializer.validated_data["quantity"],
            )
        except ReservationError as error:
            return Response({"detail": str(error)}, status=status.HTTP_409_CONFLICT)
        return Response(
            ReservationSerializer(reservation).data, status=status.HTTP_201_CREATED
        )
