from django.db import migrations


VENDOR_PREFIXES = ["PT", "CV", "UD"]
VENDOR_WORD_A = [
    "Sinar",
    "Cipta",
    "Mitra",
    "Surya",
    "Bina",
    "Prima",
    "Sentosa",
    "Global",
    "Nusa",
    "Anugerah",
    "Karya",
    "Tirta",
    "Mega",
    "Inti",
    "Delta",
    "Artha",
    "Langgeng",
    "Sejahtera",
    "Mandala",
    "Panca",
]
VENDOR_WORD_B = [
    "Niaga",
    "Logistik",
    "Teknik",
    "Mandiri",
    "Abadi",
    "Persada",
    "Solusi",
    "Utama",
    "Jaya",
    "Makmur",
    "Konstruksi",
    "Digital",
    "Pangan",
    "Medika",
    "Energi",
    "Grafika",
    "Berkah",
    "Transport",
    "Elektrik",
    "Saruna",
]
VENDOR_WORD_C = [
    "Indonesia",
    "Nusantara",
    "Perkasa",
    "Sentral",
    "Sejahtera",
    "Prima",
    "Abadi",
    "Mandiri",
    "Persada",
    "Gemilang",
]


def build_vendor_name(vendor_id: str) -> str:
    digits = "".join(character for character in vendor_id if character.isdigit())
    seed = int(digits) if digits else sum(ord(character) for character in vendor_id)
    prefix = VENDOR_PREFIXES[seed % len(VENDOR_PREFIXES)]
    word_a = VENDOR_WORD_A[seed % len(VENDOR_WORD_A)]
    word_b = VENDOR_WORD_B[(seed // len(VENDOR_WORD_A) + seed) % len(VENDOR_WORD_B)]
    word_c = VENDOR_WORD_C[(seed // len(VENDOR_WORD_B) + seed) % len(VENDOR_WORD_C)]
    return f"{prefix} {word_a} {word_b} {word_c}"


def refresh_vendor_names(apps, schema_editor):
    Vendor = apps.get_model("fraud_app", "Vendor")
    for vendor in Vendor.objects.all():
        if not vendor.vendor_name or vendor.vendor_name.startswith("Vendor_"):
            vendor.vendor_name = build_vendor_name(vendor.vendor_id)
            vendor.save(update_fields=["vendor_name"])


def revert_vendor_names(apps, schema_editor):
    Vendor = apps.get_model("fraud_app", "Vendor")
    for vendor in Vendor.objects.all():
        digits = "".join(character for character in vendor.vendor_id if character.isdigit())
        suffix = str(int(digits) - 200) if digits else vendor.vendor_id
        vendor.vendor_name = f"Vendor_{suffix}"
        vendor.save(update_fields=["vendor_name"])


class Migration(migrations.Migration):

    dependencies = [
        ("fraud_app", "0004_employee_employee_name"),
    ]

    operations = [
        migrations.RunPython(refresh_vendor_names, revert_vendor_names),
    ]
