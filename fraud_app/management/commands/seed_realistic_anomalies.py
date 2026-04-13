import random
from decimal import Decimal, ROUND_HALF_UP

from django.core.management.base import BaseCommand
from django.db import transaction

from fraud_app.models import Employee, PayrollRecord, ProcurementRecord, SalaryGrade, Vendor


FIRST_NAMES = [
    "Abimanyu",
    "Anisa",
    "Bintang",
    "Citra",
    "Dewangga",
    "Elisa",
    "Fajar",
    "Galih",
    "Hanif",
    "Intan",
    "Jovian",
    "Kezia",
    "Lintang",
    "Mahesa",
    "Nayla",
    "Orion",
    "Puspita",
    "Qinan",
    "Rendra",
    "Saskia",
    "Talita",
    "Umar",
    "Varen",
    "Wulan",
    "Yudhistira",
    "Zeline",
]

LAST_NAMES = [
    "Adiputra",
    "Baskoro",
    "Cahyono",
    "Darmawan",
    "Ernawati",
    "Firmanto",
    "Gunawan",
    "Hartono",
    "Iskandar",
    "Julianti",
    "Kusnadi",
    "Lesmana",
    "Mahardika",
    "Nugroho",
    "Oktaviani",
    "Prakoso",
    "Ramadhani",
    "Suryatama",
    "Triyono",
    "Utami",
]

DEPARTMENTS = ["Finance", "HR", "IT", "Marketing", "Operations"]
POSITIONS = ["Staff", "Senior", "Supervisor", "Manager"]
VENDOR_BANKS = ["BCA", "BNI", "BRI", "Mandiri"]


def build_employee_name(seed_value: int) -> str:
    first_name = FIRST_NAMES[seed_value % len(FIRST_NAMES)]
    last_name = LAST_NAMES[(seed_value * 3) % len(LAST_NAMES)]
    return f"{first_name} {last_name}"


def next_employee_number() -> int:
    last_employee = Employee.objects.order_by("-employee_id").first()
    if not last_employee:
        return 1000
    digits = "".join(character for character in last_employee.employee_id if character.isdigit())
    return int(digits) + 1 if digits else 1000


def next_procurement_number() -> int:
    last_procurement = ProcurementRecord.objects.order_by("-procurement_id").first()
    if not last_procurement:
        return 4000
    digits = "".join(character for character in last_procurement.procurement_id if character.isdigit())
    return int(digits) + 1 if digits else 4000


def rounded_percent(value: int, factor: float) -> int:
    return int((Decimal(value) * Decimal(str(factor))).quantize(Decimal("1"), rounding=ROUND_HALF_UP))


class Command(BaseCommand):
    help = "Tambahkan data sintetis dengan anomali/outlier yang lebih realistis agar dataset tidak terlalu sempurna."

    def add_arguments(self, parser):
        parser.add_argument("--payroll-count", type=int, default=48)
        parser.add_argument("--procurement-count", type=int, default=72)
        parser.add_argument("--seed", type=int, default=20260413)

    @transaction.atomic
    def handle(self, *args, **options):
        payroll_count = max(options["payroll_count"], 0)
        procurement_count = max(options["procurement_count"], 0)
        rng = random.Random(options["seed"])

        grades = list(SalaryGrade.objects.order_by("grade"))
        vendors = list(Vendor.objects.order_by("vendor_id"))
        if not grades or not vendors:
            self.stdout.write(self.style.ERROR("Salary grade atau vendor belum tersedia."))
            return

        payroll_employees = []
        employee_number = next_employee_number()

        for offset in range(payroll_count):
            grade = rng.choice(grades)
            department = rng.choice(DEPARTMENTS)
            position = rng.choice(POSITIONS)
            tenure = Decimal(str(round(rng.uniform(0.6, 14.8), 1)))
            employee_id = f"EMP{employee_number + offset}"
            employee = Employee.objects.create(
                employee_id=employee_id,
                employee_name=build_employee_name(employee_number + offset),
                department=department,
                position=position,
                grade=grade,
                tenure_years=tenure,
            )
            payroll_employees.append(employee)

            base_salary = int(grade.base_salary + grade.allowance)
            scenario = rng.choices(
                population=["clean", "legit_adjustment", "borderline", "subtle_fraud", "major_fraud"],
                weights=[0.35, 0.20, 0.18, 0.15, 0.12],
                k=1,
            )[0]

            if scenario == "clean":
                salary_received = base_salary + rng.randint(-25000, 25000)
                checker_approved = True
                signer_approved = True
                fraud_flag = False
            elif scenario == "legit_adjustment":
                salary_received = rounded_percent(base_salary, rng.uniform(0.93, 1.05))
                checker_approved = True
                signer_approved = rng.choice([True, False])
                fraud_flag = False
            elif scenario == "borderline":
                salary_received = rounded_percent(base_salary, rng.uniform(0.85, 1.12))
                checker_approved = rng.choice([True, False])
                signer_approved = rng.choice([True, False])
                fraud_flag = rng.random() < 0.35
            elif scenario == "subtle_fraud":
                salary_received = rounded_percent(base_salary, rng.uniform(0.76, 0.9))
                checker_approved = rng.choice([True, False])
                signer_approved = False
                fraud_flag = True
            else:
                salary_received = rounded_percent(base_salary, rng.uniform(0.45, 0.72))
                checker_approved = False
                signer_approved = rng.choice([True, False])
                fraud_flag = True

            salary_received = max(salary_received, 0)
            PayrollRecord.objects.create(
                employee=employee,
                salary_system=base_salary,
                salary_received=salary_received,
                salary_difference=abs(base_salary - salary_received),
                checker_approved=checker_approved,
                signer_approved=signer_approved,
                fraud_flag=fraud_flag,
            )

        all_employees = list(Employee.objects.select_related("grade").all())
        procurement_number = next_procurement_number()

        for offset in range(procurement_count):
            employee = rng.choice(all_employees)
            vendor = rng.choice(vendors)
            price_system = rng.randint(900000, 9600000)
            scenario = rng.choices(
                population=["clean", "rounding", "bank_mismatch_legit", "borderline", "inflated", "extreme_outlier"],
                weights=[0.34, 0.20, 0.10, 0.16, 0.14, 0.06],
                k=1,
            )[0]

            if scenario == "clean":
                price_actual = price_system + rng.randint(-30000, 30000)
                mismatch = False
                fraud_flag = False
            elif scenario == "rounding":
                price_actual = rounded_percent(price_system, rng.uniform(0.96, 1.04))
                mismatch = rng.random() < 0.15
                fraud_flag = False
            elif scenario == "bank_mismatch_legit":
                price_actual = rounded_percent(price_system, rng.uniform(0.95, 1.08))
                mismatch = True
                fraud_flag = rng.random() < 0.25
            elif scenario == "borderline":
                price_actual = rounded_percent(price_system, rng.uniform(0.78, 1.18))
                mismatch = rng.random() < 0.5
                fraud_flag = rng.random() < 0.45
            elif scenario == "inflated":
                price_actual = rounded_percent(price_system, rng.uniform(1.22, 1.75))
                mismatch = rng.random() < 0.7
                fraud_flag = True
            else:
                price_actual = rounded_percent(price_system, rng.uniform(0.12, 2.4))
                mismatch = True
                fraud_flag = True

            price_actual = max(price_actual, 1000)
            ProcurementRecord.objects.create(
                procurement_id=f"P{procurement_number + offset}",
                employee=employee,
                vendor=vendor,
                price_system=price_system,
                price_actual=price_actual,
                price_difference=abs(price_system - price_actual),
                account_mismatch_flag=mismatch,
                fraud_flag=fraud_flag,
            )

        self.stdout.write(
            self.style.SUCCESS(
                f"Data sintetis ditambahkan: {payroll_count} payroll baru, {procurement_count} procurement baru."
            )
        )
        self.stdout.write(
            self.style.SUCCESS(
                f"Total sekarang: {PayrollRecord.objects.count()} payroll, {ProcurementRecord.objects.count()} procurement."
            )
        )
