from rest_framework import serializers

from reservations.models import Reservation, ReservationItem


class ReservationCreateSerializer(serializers.Serializer):
    ticket_type = serializers.UUIDField()
    quantity = serializers.IntegerField(min_value=1)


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
