from django.utils.translation import gettext_lazy as _
from rest_framework import serializers

from reservations.models import Reservation, ReservationItem
from reservations.services import MAX_TICKETS_PER_USER


class ReservationItemCreateSerializer(serializers.Serializer):
    ticket_type = serializers.UUIDField()
    quantity = serializers.IntegerField(min_value=1)


class ReservationCreateSerializer(serializers.Serializer):
    event = serializers.UUIDField()
    items = ReservationItemCreateSerializer(
        many=True, allow_empty=False, max_length=MAX_TICKETS_PER_USER
    )

    def validate_items(self, items):
        ticket_types = {item["ticket_type"] for item in items}
        if len(ticket_types) != len(items):
            raise serializers.ValidationError(
                _("Each ticket type can appear only once.")
            )
        return items


class ReservationItemSerializer(serializers.ModelSerializer):
    ticket_type = serializers.CharField(source="ticket_type.name", read_only=True)

    class Meta:
        model = ReservationItem
        fields = ["ticket_type", "quantity", "unit_price"]
        read_only_fields = fields


class ReservationSerializer(serializers.ModelSerializer):
    id = serializers.UUIDField(source="public_id", read_only=True)
    event = serializers.CharField(source="event.title", read_only=True)
    items = ReservationItemSerializer(many=True, read_only=True)

    class Meta:
        model = Reservation
        fields = ["id", "event", "items", "status", "expires_at"]
        read_only_fields = fields
