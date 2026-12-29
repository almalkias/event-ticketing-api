from rest_framework import serializers

from reservations.models import Reservation


class ReservationCreateSerializer(serializers.Serializer):
    ticket_type = serializers.UUIDField()
    quantity = serializers.IntegerField(min_value=1)


class ReservationSerializer(serializers.ModelSerializer):
    id = serializers.UUIDField(source="public_id", read_only=True)
    event = serializers.CharField(source="ticket_type.event.title", read_only=True)
    ticket_type = serializers.CharField(source="ticket_type.name", read_only=True)

    class Meta:
        model = Reservation
        fields = [
            "id",
            "event",
            "ticket_type",
            "quantity",
            "unit_price",
            "status",
            "expires_at",
        ]
        read_only_fields = fields
