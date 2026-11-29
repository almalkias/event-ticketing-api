from rest_framework import serializers

from events.models import Event


class EventSerializer(serializers.ModelSerializer):
    id = serializers.UUIDField(source="public_id", read_only=True)
    organization = serializers.CharField(source="organization.name", read_only=True)

    class Meta:
        model = Event
        fields = ["id", "title", "city", "starts_at", "organization"]
