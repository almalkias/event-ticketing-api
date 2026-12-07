from django.utils.translation import gettext_lazy as _
from rest_framework import serializers

from events.models import Event, TicketType


class EventSerializer(serializers.ModelSerializer):
    id = serializers.UUIDField(source="public_id", read_only=True)
    organization = serializers.CharField(source="organization.name", read_only=True)

    class Meta:
        model = Event
        fields = ["id", "title", "city", "starts_at", "organization"]


class TicketTypeSerializer(serializers.ModelSerializer):
    id = serializers.UUIDField(source="public_id", read_only=True)

    class Meta:
        model = TicketType
        fields = ["id", "name", "price"]


class EventDetailSerializer(EventSerializer):
    ticket_types = TicketTypeSerializer(many=True, read_only=True)

    class Meta(EventSerializer.Meta):
        fields = [
            *EventSerializer.Meta.fields,
            "description",
            "venue",
            "ends_at",
            "ticket_types",
        ]


class EventWriteSerializer(serializers.ModelSerializer):
    id = serializers.UUIDField(source="public_id", read_only=True)

    class Meta:
        model = Event
        fields = [
            "id",
            "title",
            "description",
            "venue",
            "city",
            "starts_at",
            "ends_at",
            "status",
        ]
        read_only_fields = ["status"]

    def validate(self, attrs):
        starts_at = attrs.get("starts_at", getattr(self.instance, "starts_at", None))
        ends_at = attrs.get("ends_at", getattr(self.instance, "ends_at", None))
        if ends_at <= starts_at:
            raise serializers.ValidationError(
                {"ends_at": _("Event must end after it starts.")}
            )
        return attrs
