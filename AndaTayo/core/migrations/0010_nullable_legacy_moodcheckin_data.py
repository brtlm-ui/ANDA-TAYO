from django.db import migrations


def make_legacy_fields_nullable(apps, schema_editor):
    connection = schema_editor.connection
    if connection.vendor != 'mysql':
        return

    table = 'core_moodcheckin'
    with connection.cursor() as cursor:
        tables = connection.introspection.table_names(cursor)
        if table not in tables:
            return
        columns = {
            column.name
            for column in connection.introspection.get_table_description(cursor, table)
        }

    quote = connection.ops.quote_name
    for column in ('mood_probabilities', 'suggestions'):
        if column in columns:
            schema_editor.execute(
                f'ALTER TABLE {quote(table)} MODIFY COLUMN {quote(column)} JSON NULL'
            )


class Migration(migrations.Migration):
    dependencies = [
        ('core', '0009_moodcheckin'),
    ]

    atomic = False

    operations = [
        migrations.RunPython(make_legacy_fields_nullable, migrations.RunPython.noop),
    ]
