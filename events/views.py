from django.http import JsonResponse

from events.models import Event, EventStatus


def event_list(request):
    events = Event.objects.filter(status=EventStatus.PUBLISHED).order_by("starts_at")

    data = [
        {
            "id": event.public_id,
            "title": event.title,
            "city": event.city,
            "starts_at": event.starts_at,
            "organization": event.organization.name,
        }
        for event in events
    ]
    return JsonResponse({"results": data})
