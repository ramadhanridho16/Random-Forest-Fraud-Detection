from datetime import datetime
from pathlib import Path

from django.contrib import messages
from django.db.models import Sum
from django.shortcuts import get_object_or_404, redirect, render

from .forms import PayrollEntryForm, ProcurementEntryForm
from .ml import (
    get_payroll_prediction_result,
    get_procurement_prediction_result,
    predict_payroll_fraud,
    predict_procurement_fraud,
)
from .models import Employee, PayrollRecord, ProcurementRecord, SalaryGrade, Vendor


def dashboard(request):
    payroll_summary = {
        "total": PayrollRecord.objects.count(),
        "fraud_total": PayrollRecord.objects.filter(fraud_flag=True).count(),
        "salary_gap": PayrollRecord.objects.aggregate(total=Sum("salary_difference"))["total"] or 0,
    }
    procurement_summary = {
        "total": ProcurementRecord.objects.count(),
        "fraud_total": ProcurementRecord.objects.filter(fraud_flag=True).count(),
        "price_gap": ProcurementRecord.objects.aggregate(total=Sum("price_difference"))["total"] or 0,
    }

    context = {
        "employee_count": Employee.objects.count(),
        "vendor_count": Vendor.objects.count(),
        "salary_grade_count": SalaryGrade.objects.count(),
        "payroll_summary": payroll_summary,
        "procurement_summary": procurement_summary,
        "recent_payrolls": PayrollRecord.objects.select_related("employee")[:10],
        "recent_procurements": ProcurementRecord.objects.select_related("employee", "vendor")[:10],
    }
    return render(request, "fraud_app/dashboard.html", context)


def employee_list(request):
    employees = Employee.objects.select_related("grade").all()
    return render(request, "fraud_app/employee_list.html", {"employees": employees})


def payroll_list(request):
    payrolls = PayrollRecord.objects.select_related("employee").all()
    return render(request, "fraud_app/payroll_list.html", {"payrolls": payrolls})


def procurement_list(request):
    procurements = ProcurementRecord.objects.select_related("employee", "vendor").all()
    return render(
        request,
        "fraud_app/procurement_list.html",
        {"procurements": procurements},
    )


def _format_model_time(model_path: str) -> str:
    path = Path(model_path)
    if not path.exists():
        return "Belum pernah dilatih"
    return datetime.fromtimestamp(path.stat().st_mtime).strftime("%d %b %Y %H:%M")


def _build_fraud_rate(total_rows: int, fraud_rows: int, label: str, accent: str) -> dict:
    rate = round((fraud_rows / total_rows) * 100, 2) if total_rows else 0.0
    return {
        "label": label,
        "total_rows": total_rows,
        "fraud_rows": fraud_rows,
        "safe_rows": max(total_rows - fraud_rows, 0),
        "rate": rate,
        "accent": accent,
        "degrees": round((rate / 100) * 360, 2),
    }


def _prediction_context(request, payroll_form=None, procurement_form=None, active_input_tab: str = "payroll") -> dict:
    payroll_result = get_payroll_prediction_result()
    procurement_result = get_procurement_prediction_result()
    return {
        "payroll_result": payroll_result,
        "procurement_result": procurement_result,
        "payroll_trained_at": _format_model_time(payroll_result.model_path),
        "procurement_trained_at": _format_model_time(procurement_result.model_path),
        "payroll_rate": _build_fraud_rate(
            PayrollRecord.objects.count(),
            PayrollRecord.objects.filter(fraud_flag=True).count(),
            "Payroll Fraud Rate",
            "var(--accent-blue)",
        ),
        "procurement_rate": _build_fraud_rate(
            ProcurementRecord.objects.count(),
            ProcurementRecord.objects.filter(fraud_flag=True).count(),
            "Procurement Fraud Rate",
            "var(--accent-red)",
        ),
        "payroll_form": payroll_form or PayrollEntryForm(),
        "procurement_form": procurement_form or ProcurementEntryForm(),
        "active_input_tab": active_input_tab,
        "latest_prediction": request.session.pop("latest_prediction", None),
    }


def _store_prediction_panel(request, *, module: str, record_id: str, predicted_fraud: bool, fraud_probability: float):
    request.session["latest_prediction"] = {
        "module": module,
        "record_id": record_id,
        "predicted_fraud": predicted_fraud,
        "fraud_probability": fraud_probability,
    }


def fraud_prediction(request):
    payroll_form = PayrollEntryForm()
    procurement_form = ProcurementEntryForm()
    active_input_tab = "payroll"

    if request.method == "POST":
        action = request.POST.get("action")

        if action == "retrain":
            get_payroll_prediction_result(retrain=True)
            get_procurement_prediction_result(retrain=True)
            messages.success(request, "Model Random Forest berhasil di-train ulang dari data SQLite terbaru.")
            return redirect("fraud_prediction")

        if action == "generate_payroll":
            active_input_tab = "payroll"
            payroll_form = PayrollEntryForm(initial=PayrollEntryForm.generated_initial())
            messages.info(request, "Contoh input payroll berhasil dibuat. Silakan cek lalu klik Submit Payroll untuk mendeteksi fraud.")
        elif action == "submit_payroll":
            active_input_tab = "payroll"
            payroll_form = PayrollEntryForm(request.POST)
            if payroll_form.is_valid():
                prediction = predict_payroll_fraud(payroll_form.to_feature_dict())
                record = payroll_form.save(
                    predicted_fraud=prediction.predicted_fraud,
                    fraud_probability=prediction.fraud_probability,
                )
                label = "FRAUD" if prediction.predicted_fraud else "NORMAL"
                _store_prediction_panel(
                    request,
                    module="Payroll",
                    record_id=record.employee.employee_id,
                    predicted_fraud=prediction.predicted_fraud,
                    fraud_probability=prediction.fraud_probability,
                )
                messages.success(
                    request,
                    f"Payroll {record.employee.employee_id} berhasil disimpan. Sistem memprediksi: {label} ({prediction.fraud_probability}% probabilitas fraud).",
                )
                return redirect("fraud_prediction")
            messages.error(request, "Input payroll ditolak. Periksa tipe data dan aturan validasi pada field yang ditandai.")

        if action == "generate_procurement":
            active_input_tab = "procurement"
            procurement_form = ProcurementEntryForm(initial=ProcurementEntryForm.generated_initial())
            messages.info(request, "Contoh input procurement berhasil dibuat. Silakan cek lalu klik Submit Procurement untuk mendeteksi fraud.")
        elif action == "submit_procurement":
            active_input_tab = "procurement"
            procurement_form = ProcurementEntryForm(request.POST)
            if procurement_form.is_valid():
                prediction = predict_procurement_fraud(procurement_form.to_feature_dict())
                record = procurement_form.save(
                    predicted_fraud=prediction.predicted_fraud,
                    fraud_probability=prediction.fraud_probability,
                )
                label = "FRAUD" if prediction.predicted_fraud else "NORMAL"
                _store_prediction_panel(
                    request,
                    module="Procurement",
                    record_id=record.procurement_id,
                    predicted_fraud=prediction.predicted_fraud,
                    fraud_probability=prediction.fraud_probability,
                )
                messages.success(
                    request,
                    f"Procurement {record.procurement_id} berhasil disimpan. Sistem memprediksi: {label} ({prediction.fraud_probability}% probabilitas fraud).",
                )
                return redirect("fraud_prediction")
            messages.error(request, "Input procurement ditolak. Sistem tidak akan menyimpan data yang tidak sesuai tipe atau aturan model.")

    return render(
        request,
        "fraud_app/fraud_prediction.html",
        _prediction_context(request, payroll_form, procurement_form, active_input_tab),
    )


def employee_detail(request, employee_id: str):
    employee = get_object_or_404(
        Employee.objects.select_related("grade").prefetch_related("procurements__vendor"),
        employee_id=employee_id,
    )
    payroll_record = PayrollRecord.objects.filter(employee=employee).first()
    return render(
        request,
        "fraud_app/employee_detail.html",
        {"employee": employee, "payroll_record": payroll_record},
    )
