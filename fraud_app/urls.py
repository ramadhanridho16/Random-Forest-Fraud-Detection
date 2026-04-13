from django.urls import path

from . import views


urlpatterns = [
    path("", views.dashboard, name="dashboard"),
    path("employees/", views.employee_list, name="employee_list"),
    path("employees/<str:employee_id>/", views.employee_detail, name="employee_detail"),
    path("payroll/", views.payroll_list, name="payroll_list"),
    path("procurement/", views.procurement_list, name="procurement_list"),
    path("predictions/", views.fraud_prediction, name="fraud_prediction"),
]
