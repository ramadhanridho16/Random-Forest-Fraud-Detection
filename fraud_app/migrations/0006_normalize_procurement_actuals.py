from django.db import migrations, models


def normalize_procurement_actuals(apps, schema_editor):
    ProcurementRecord = apps.get_model("fraud_app", "ProcurementRecord")
    for record in ProcurementRecord.objects.all().iterator():
        normalized_actual = abs(int(record.price_actual))
        normalized_difference = abs(int(record.price_system) - normalized_actual)
        ProcurementRecord.objects.filter(pk=record.pk).update(
            price_actual=normalized_actual,
            price_difference=normalized_difference,
        )


class Migration(migrations.Migration):
    atomic = False

    dependencies = [
        ("fraud_app", "0005_refresh_vendor_names"),
    ]

    operations = [
        migrations.RunPython(normalize_procurement_actuals, migrations.RunPython.noop),
        migrations.AlterField(
            model_name="procurementrecord",
            name="price_actual",
            field=models.PositiveBigIntegerField(),
        ),
    ]
