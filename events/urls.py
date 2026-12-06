from django.urls import path

from events import views

app_name = "events"

urlpatterns = [
    path("events/", views.EventListView.as_view(), name="event-list"),
    path(
        "events/<uuid:public_id>/", views.EventDetailView.as_view(), name="event-detail"
    ),
    path(
        "organizations/<uuid:organization_id>/events/",
        views.EventCreateView.as_view(),
        name="organization-event-create",
    ),
    path(
        "events/<uuid:public_id>/publish/",
        views.EventPublishView.as_view(),
        name="event-publish",
    ),
    path(
        "events/<uuid:public_id>/cancel/",
        views.EventCancelView.as_view(),
        name="event-cancel",
    ),
]
