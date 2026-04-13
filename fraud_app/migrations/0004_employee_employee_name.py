from django.db import migrations, models


FIRST_NAMES = [
    "Ari",
    "Bagas",
    "Cahya",
    "Dimas",
    "Eka",
    "Farhan",
    "Gilang",
    "Hana",
    "Indra",
    "Jihan",
    "Kevin",
    "Laras",
    "Mira",
    "Nadia",
    "Oka",
    "Putri",
    "Raka",
    "Salsa",
    "Tegar",
    "Ulfa",
    "Vina",
    "Wahyu",
    "Yoga",
    "Zahra",
]

LAST_NAMES = [
    "Pratama",
    "Saputra",
    "Nugraha",
    "Maharani",
    "Kusuma",
    "Permata",
    "Wijaya",
    "Lestari",
    "Hidayat",
    "Ananda",
    "Setiawan",
    "Maulana",
    "Kirana",
    "Santoso",
    "Cahyani",
    "Ramadhan",
    "Winata",
    "Handoko",
    "Puspita",
    "Firmansyah",
]


def build_dummy_employee_name(employee_id: str) -> str:
    digits = "".join(character for character in employee_id if character.isdigit())
    seed = int(digits) if digits else sum(ord(character) for character in employee_id)
    first_name = FIRST_NAMES[seed % len(FIRST_NAMES)]
    last_name = LAST_NAMES[((seed // len(FIRST_NAMES)) + seed) % len(LAST_NAMES)]
    return f"{first_name} {last_name}"


def populate_employee_names(apps, schema_editor):
    Employee = apps.get_model("fraud_app", "Employee")
    for employee in Employee.objects.all():
        if not employee.employee_name:
            employee.employee_name = build_dummy_employee_name(employee.employee_id)
            employee.save(update_fields=["employee_name"])


def clear_employee_names(apps, schema_editor):
    Employee = apps.get_model("fraud_app", "Employee")
    Employee.objects.update(employee_name="")


class Migration(migrations.Migration):

    dependencies = [
        ("fraud_app", "0003_payrollrecord_fraud_probability_and_more"),
    ]

    operations = [
        migrations.AddField(
            model_name="employee",
            name="employee_name",
            field=models.CharField(blank=True, default="", max_length=120),
        ),
        migrations.RunPython(populate_employee_names, clear_employee_names),
    ]
