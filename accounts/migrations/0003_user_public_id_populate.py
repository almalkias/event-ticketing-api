import uuid

from django.db import migrations

BATCH_SIZE = 1000


def populate_public_id(apps, schema_editor):
    User = apps.get_model("accounts", "User")
    batch = []
    users = User.objects.filter(public_id__isnull=True).only("pk")
    for user in users.iterator(chunk_size=BATCH_SIZE):
        user.public_id = uuid.uuid4()
        batch.append(user)
        if len(batch) == BATCH_SIZE:
            User.objects.bulk_update(batch, ["public_id"])
            batch = []
    User.objects.bulk_update(batch, ["public_id"])


class Migration(migrations.Migration):
    dependencies = [
        ("accounts", "0002_user_public_id_add_nullable"),
    ]

    operations = [
        migrations.RunPython(populate_public_id, migrations.RunPython.noop),
    ]