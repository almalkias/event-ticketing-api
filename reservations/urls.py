from django.urls import path

from reservations import views

app_name = "reservations"

urlpatterns = [
    path(
        "reservations/",
        views.ReservationListCreateView.as_view(),
        name="reservation-list",
    ),
]
