from __future__ import annotations

import re
from decimal import Decimal

from django import forms

from .models import Employee, PayrollRecord, ProcurementRecord, Vendor


YES_NO_CHOICES = (
    (True, "Ya"),
    (False, "Tidak"),
)


class PayrollEntryForm(forms.Form):
    employee = forms.ModelChoiceField(
        queryset=Employee.objects.select_related("grade").all(),
        label="Karyawan",
    )
    salary_system = forms.IntegerField(label="Gaji Sistem", min_value=0)
    salary_received = forms.IntegerField(label="Gaji Diterima", min_value=0)
    salary_difference = forms.IntegerField(label="Selisih Gaji", min_value=0)
    checker_approved = forms.TypedChoiceField(
        label="Checker Approved",
        choices=YES_NO_CHOICES,
        coerce=lambda value: value in (True, "True", "true", "1", "on"),
    )
    signer_approved = forms.TypedChoiceField(
        label="Signer Approved",
        choices=YES_NO_CHOICES,
        coerce=lambda value: value in (True, "True", "true", "1", "on"),
    )

    def clean(self):
        cleaned_data = super().clean()
        salary_system = cleaned_data.get("salary_system")
        salary_received = cleaned_data.get("salary_received")
        salary_difference = cleaned_data.get("salary_difference")

        if salary_system is None or salary_received is None or salary_difference is None:
            return cleaned_data

        expected_difference = abs(salary_system - salary_received)
        if salary_difference != expected_difference:
            self.add_error(
                "salary_difference",
                f"Selisih gaji harus sama dengan |salary_system - salary_received| = {expected_difference}.",
            )
        return cleaned_data

    def to_feature_dict(self) -> dict:
        employee = self.cleaned_data["employee"]
        return {
            "department": employee.department,
            "position": employee.position,
            "grade": employee.grade.grade,
            "tenure_years": float(employee.tenure_years),
            "salary_system": self.cleaned_data["salary_system"],
            "salary_received": self.cleaned_data["salary_received"],
            "salary_difference": self.cleaned_data["salary_difference"],
            "checker_approved": int(self.cleaned_data["checker_approved"]),
            "signer_approved": int(self.cleaned_data["signer_approved"]),
        }

    def save(self, *, predicted_fraud: bool, fraud_probability: float) -> PayrollRecord:
        if not self.is_valid():
            raise ValueError("Form payroll belum valid.")

        record, _ = PayrollRecord.objects.update_or_create(
            employee=self.cleaned_data["employee"],
            defaults={
                "salary_system": self.cleaned_data["salary_system"],
                "salary_received": self.cleaned_data["salary_received"],
                "salary_difference": self.cleaned_data["salary_difference"],
                "checker_approved": self.cleaned_data["checker_approved"],
                "signer_approved": self.cleaned_data["signer_approved"],
                "fraud_flag": predicted_fraud,
                "fraud_probability": fraud_probability,
            },
        )
        return record

    @classmethod
    def generated_initial(cls) -> dict:
        employee = Employee.objects.select_related("grade").order_by("employee_id").first()
        if employee is None:
            return {}

        base_salary = employee.grade.base_salary + employee.grade.allowance
        salary_received = int(Decimal(base_salary) * Decimal("0.88"))
        return {
            "employee": employee.pk,
            "salary_system": base_salary,
            "salary_received": salary_received,
            "salary_difference": abs(base_salary - salary_received),
            "checker_approved": True,
            "signer_approved": False,
        }


class ProcurementEntryForm(forms.Form):
    procurement_id = forms.CharField(label="Procurement ID", max_length=20)
    employee = forms.ModelChoiceField(
        queryset=Employee.objects.select_related("grade").all(),
        label="Karyawan",
    )
    vendor = forms.ModelChoiceField(queryset=Vendor.objects.all(), label="Vendor")
    price_system = forms.IntegerField(label="Harga Sistem", min_value=0)
    price_actual = forms.IntegerField(label="Harga Aktual", min_value=0)
    price_difference = forms.IntegerField(label="Selisih Harga", min_value=0)
    account_mismatch_flag = forms.TypedChoiceField(
        label="Account Mismatch",
        choices=YES_NO_CHOICES,
        coerce=lambda value: value in (True, "True", "true", "1", "on"),
    )

    def clean_procurement_id(self) -> str:
        procurement_id = self.cleaned_data["procurement_id"].strip().upper()
        if not re.fullmatch(r"P\d{4,}", procurement_id):
            raise forms.ValidationError("Format procurement_id harus seperti P4001.")
        if ProcurementRecord.objects.filter(procurement_id=procurement_id).exists():
            raise forms.ValidationError("procurement_id sudah ada. Gunakan ID baru.")
        return procurement_id

    def clean(self):
        cleaned_data = super().clean()
        price_system = cleaned_data.get("price_system")
        price_actual = cleaned_data.get("price_actual")
        price_difference = cleaned_data.get("price_difference")

        if price_system is None or price_actual is None or price_difference is None:
            return cleaned_data

        expected_difference = abs(price_system - price_actual)
        if price_difference != expected_difference:
            self.add_error(
                "price_difference",
                f"Selisih harga harus sama dengan |price_system - price_actual| = {expected_difference}.",
            )
        return cleaned_data

    def to_feature_dict(self) -> dict:
        employee = self.cleaned_data["employee"]
        vendor = self.cleaned_data["vendor"]
        return {
            "department": employee.department,
            "position": employee.position,
            "grade": employee.grade.grade,
            "vendor_bank": vendor.bank_name,
            "tenure_years": float(employee.tenure_years),
            "price_system": self.cleaned_data["price_system"],
            "price_actual": self.cleaned_data["price_actual"],
            "price_difference": self.cleaned_data["price_difference"],
            "account_mismatch_flag": int(self.cleaned_data["account_mismatch_flag"]),
        }

    def save(self, *, predicted_fraud: bool, fraud_probability: float) -> ProcurementRecord:
        if not self.is_valid():
            raise ValueError("Form procurement belum valid.")

        return ProcurementRecord.objects.create(
            procurement_id=self.cleaned_data["procurement_id"],
            employee=self.cleaned_data["employee"],
            vendor=self.cleaned_data["vendor"],
            price_system=self.cleaned_data["price_system"],
            price_actual=self.cleaned_data["price_actual"],
            price_difference=self.cleaned_data["price_difference"],
            account_mismatch_flag=self.cleaned_data["account_mismatch_flag"],
            fraud_flag=predicted_fraud,
            fraud_probability=fraud_probability,
        )

    @classmethod
    def generated_initial(cls) -> dict:
        employee = Employee.objects.select_related("grade").order_by("employee_id").first()
        vendor = Vendor.objects.order_by("vendor_id").first()
        if employee is None or vendor is None:
            return {}

        latest = ProcurementRecord.objects.order_by("-procurement_id").first()
        next_number = 4000
        if latest:
            match = re.search(r"(\d+)$", latest.procurement_id)
            if match:
                next_number = int(match.group(1)) + 1

        price_system = 3250000
        price_actual = 2740000
        return {
            "procurement_id": f"P{next_number}",
            "employee": employee.pk,
            "vendor": vendor.pk,
            "price_system": price_system,
            "price_actual": price_actual,
            "price_difference": abs(price_system - price_actual),
            "account_mismatch_flag": True,
        }
