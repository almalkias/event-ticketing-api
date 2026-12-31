from django.db import migrations


def copy_reservations_to_items(apps, schema_editor):
    Reservation = apps.get_model("reservations", "Reservation")
    ReservationItem = apps.get_model("reservations", "ReservationItem")

    old_reservations = Reservation.objects.filter(event=None)
    for reservation in old_reservations.select_related("ticket_type"):
        ReservationItem.objects.create(
            reservation=reservation,
            ticket_type=reservation.ticket_type,
            quantity=reservation.quantity,
            unit_price=reservation.unit_price,
        )
        reservation.event_id = reservation.ticket_type.event_id
        reservation.save(update_fields=["event"])


class Migration(migrations.Migration):
    dependencies = [
        ("reservations", "0003_reservation_event"),
    ]

    operations = [
        migrations.RunPython(copy_reservations_to_items, migrations.RunPython.noop),
    ]