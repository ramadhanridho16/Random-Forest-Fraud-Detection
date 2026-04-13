from django.contrib import admin

from .models import Employee, PayrollRecord, ProcurementRecord, SalaryGrade, Vendor


@admin.register(SalaryGrade)
class SalaryGradeAdmin(admin.ModelAdmin):
    list_display = ("grade", "base_salary", "allowance")
    search_fields = ("grade",)


@admin.register(Employee)
class EmployeeAdmin(admin.ModelAdmin):
    list_display = ("employee_id", "department", "position", "grade", "tenure_years")
    list_filter = ("department", "position", "grade")
    search_fields = ("employee_id",)


@admin.register(PayrollRecord)
class PayrollRecordAdmin(admin.ModelAdmin):
    list_display = (
        "employee",
        "salary_system",
        "salary_received",
        "salary_difference",
        "checker_approved",
        "signer_approved",
        "fraud_flag",
    )
    list_filter = ("fraud_flag", "checker_approved", "signer_approved")
    search_fields = ("employee__employee_id",)


@admin.register(Vendor)
class VendorAdmin(admin.ModelAdmin):
    list_display = ("vendor_id", "vendor_name", "bank_name", "account_number")
    list_filter = ("bank_name",)
    search_fields = ("vendor_id", "vendor_name", "account_number")


@admin.register(ProcurementRecord)
class ProcurementRecordAdmin(admin.ModelAdmin):
    list_display = (
        "procurement_id",
        "employee",
        "vendor",
        "price_system",
        "price_actual",
        "price_difference",
        "account_mismatch_flag",
        "fraud_flag",
    )
    list_filter = ("fraud_flag", "account_mismatch_flag", "vendor__bank_name")
    search_fields = ("procurement_id", "employee__employee_id", "vendor__vendor_name")
