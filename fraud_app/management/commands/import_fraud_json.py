import json
import os
import re
from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from fraud_app.models import (
    Employee,
    PayrollRecord,
    ProcurementRecord,
    SalaryGrade,
    Vendor,
)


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


def build_dummy_employee_name(employee_id: str) -> str:
    match = re.search(r"(\d+)$", employee_id)
    seed = int(match.group(1)) if match else sum(ord(char) for char in employee_id)
    first_name = FIRST_NAMES[seed % len(FIRST_NAMES)]
    last_name = LAST_NAMES[((seed // len(FIRST_NAMES)) + seed) % len(LAST_NAMES)]
    return f"{first_name} {last_name}"


def build_vendor_name(vendor_id: str) -> str:
    match = re.search(r"(\d+)$", vendor_id)
    seed = int(match.group(1)) if match else sum(ord(char) for char in vendor_id)
    prefix = VENDOR_PREFIXES[seed % len(VENDOR_PREFIXES)]
    word_a = VENDOR_WORD_A[seed % len(VENDOR_WORD_A)]
    word_b = VENDOR_WORD_B[(seed // len(VENDOR_WORD_A) + seed) % len(VENDOR_WORD_B)]
    word_c = VENDOR_WORD_C[(seed // len(VENDOR_WORD_B) + seed) % len(VENDOR_WORD_C)]
    return f"{prefix} {word_a} {word_b} {word_c}"


def normalize_vendor_name(vendor_id: str, vendor_name: str | None) -> str:
    if not vendor_name or vendor_name.startswith("Vendor_"):
        return build_vendor_name(vendor_id)
    return vendor_name


def normalize_price_actual(value: int) -> int:
    return abs(int(value))


class Command(BaseCommand):
    help = "Import dataset/fraud_system_full.json ke database SQLite"

    def add_arguments(self, parser):
        parser.add_argument(
            "--path",
            default=None,
            help="Path file JSON. Default mengikuti DATASET_JSON_PATH dari .env",
        )

    @transaction.atomic
    def handle(self, *args, **options):
        configured_path = os.environ.get(
            "DATASET_JSON_PATH",
            "dataset/fraud_system_full.json",
        )
        default_path = settings.BASE_DIR / Path(configured_path)
        dataset_path = Path(options["path"]) if options["path"] else default_path

        if not dataset_path.exists():
            raise CommandError(f"File dataset tidak ditemukan: {dataset_path}")

        payload = json.loads(dataset_path.read_text(encoding="utf-8"))

        salary_grade_map = {}
        for item in payload.get("salary_grade", []):
            grade, _ = SalaryGrade.objects.update_or_create(
                grade=item["grade"],
                defaults={
                    "base_salary": item["base_salary"],
                    "allowance": item["allowance"],
                },
            )
            salary_grade_map[grade.grade] = grade

        employee_map = {}
        for item in payload.get("employees", []):
            employee_name = item.get("employee_name") or build_dummy_employee_name(item["employee_id"])
            employee, _ = Employee.objects.update_or_create(
                employee_id=item["employee_id"],
                defaults={
                    "employee_name": employee_name,
                    "department": item["department"],
                    "position": item["position"],
                    "grade": salary_grade_map[item["grade"]],
                    "tenure_years": item["tenure_years"],
                },
            )
            employee_map[employee.employee_id] = employee

        vendor_map = {}
        for item in payload.get("vendors", []):
            vendor, _ = Vendor.objects.update_or_create(
                vendor_id=item["vendor_id"],
                defaults={
                    "vendor_name": normalize_vendor_name(item["vendor_id"], item.get("vendor_name")),
                    "bank_name": item["bank_name"],
                    "account_number": item["account_number"],
                },
            )
            vendor_map[vendor.vendor_id] = vendor

        for item in payload.get("payroll", []):
            PayrollRecord.objects.update_or_create(
                employee=employee_map[item["employee_id"]],
                defaults={
                    "salary_system": item["salary_system"],
                    "salary_received": item["salary_received"],
                    "salary_difference": item["salary_difference"],
                    "checker_approved": bool(item["checker_approved"]),
                    "signer_approved": bool(item["signer_approved"]),
                    "fraud_flag": bool(item["fraud_flag"]),
                },
            )

        for item in payload.get("procurement", []):
            price_actual = normalize_price_actual(item["price_actual"])
            ProcurementRecord.objects.update_or_create(
                procurement_id=item["procurement_id"],
                defaults={
                    "employee": employee_map[item["employee_id"]],
                    "vendor": vendor_map[item["vendor_id"]],
                    "price_system": item["price_system"],
                    "price_actual": price_actual,
                    "price_difference": abs(int(item["price_system"]) - price_actual),
                    "account_mismatch_flag": bool(item["account_mismatch_flag"]),
                    "fraud_flag": bool(item["fraud_flag"]),
                },
            )

        self.stdout.write(
            self.style.SUCCESS(
                "Import selesai: "
                f"{Employee.objects.count()} employee, "
                f"{PayrollRecord.objects.count()} payroll, "
                f"{Vendor.objects.count()} vendor, "
                f"{ProcurementRecord.objects.count()} procurement."
            )
        )
