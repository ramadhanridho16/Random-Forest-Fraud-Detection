from django.db import models


class SalaryGrade(models.Model):
    grade = models.CharField(max_length=10, unique=True)
    base_salary = models.PositiveBigIntegerField()
    allowance = models.PositiveBigIntegerField()

    class Meta:
        ordering = ["grade"]

    def __str__(self) -> str:
        return self.grade


class Employee(models.Model):
    employee_id = models.CharField(max_length=20, unique=True)
    employee_name = models.CharField(max_length=120, blank=True, default="")
    department = models.CharField(max_length=100)
    position = models.CharField(max_length=100)
    grade = models.ForeignKey(
        SalaryGrade,
        on_delete=models.PROTECT,
        related_name="employees",
    )
    tenure_years = models.DecimalField(max_digits=4, decimal_places=1)

    class Meta:
        ordering = ["employee_id"]

    def __str__(self) -> str:
        return self.employee_name or self.employee_id


class PayrollRecord(models.Model):
    employee = models.OneToOneField(
        Employee,
        on_delete=models.CASCADE,
        related_name="payroll_record",
    )
    salary_system = models.PositiveBigIntegerField()
    salary_received = models.PositiveBigIntegerField()
    salary_difference = models.BigIntegerField()
    checker_approved = models.BooleanField(default=False)
    signer_approved = models.BooleanField(default=False)
    fraud_flag = models.BooleanField(default=False)
    fraud_probability = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True)

    class Meta:
        ordering = ["employee__employee_id"]

    def __str__(self) -> str:
        return f"Payroll {self.employee.employee_id}"


class Vendor(models.Model):
    vendor_id = models.CharField(max_length=20, unique=True)
    vendor_name = models.CharField(max_length=255)
    bank_name = models.CharField(max_length=100)
    account_number = models.CharField(max_length=50)

    class Meta:
        ordering = ["vendor_id"]

    def __str__(self) -> str:
        return self.vendor_name


class ProcurementRecord(models.Model):
    procurement_id = models.CharField(max_length=20, unique=True)
    employee = models.ForeignKey(
        Employee,
        on_delete=models.PROTECT,
        related_name="procurements",
    )
    vendor = models.ForeignKey(
        Vendor,
        on_delete=models.PROTECT,
        related_name="procurements",
    )
    price_system = models.PositiveBigIntegerField()
    price_actual = models.PositiveBigIntegerField()
    price_difference = models.BigIntegerField()
    account_mismatch_flag = models.BooleanField(default=False)
    fraud_flag = models.BooleanField(default=False)
    fraud_probability = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True)

    class Meta:
        ordering = ["procurement_id"]

    def __str__(self) -> str:
        return self.procurement_id
