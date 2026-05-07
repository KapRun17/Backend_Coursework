from django.conf import settings
from django.db import migrations


def reconcile_existing_schema(apps, schema_editor):
    """Приводит существующую локальную SQLite-базу к текущему состоянию моделей."""
    connection = schema_editor.connection
    introspection = connection.introspection
    existing_tables = set(introspection.table_names())

    Reservation = apps.get_model('reservations', 'Reservation')
    Purchase = apps.get_model('reservations', 'Purchase')

    reservation_table = Reservation._meta.db_table
    purchase_table = Purchase._meta.db_table

    if reservation_table in existing_tables:
        reservation_columns = {
            column.name for column in introspection.get_table_description(connection.cursor(), reservation_table)
        }
        if 'user_id' not in reservation_columns:
            schema_editor.add_field(Reservation, Reservation._meta.get_field('user'))

    if purchase_table not in existing_tables:
        schema_editor.create_model(Purchase)
    else:
        purchase_columns = {
            column.name for column in introspection.get_table_description(connection.cursor(), purchase_table)
        }
        if 'user_id' not in purchase_columns:
            schema_editor.add_field(Purchase, Purchase._meta.get_field('user'))


class Migration(migrations.Migration):

    dependencies = [
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
        ('reservations', '0001_initial'),
    ]

    operations = [
        migrations.RunPython(reconcile_existing_schema, migrations.RunPython.noop),
    ]
