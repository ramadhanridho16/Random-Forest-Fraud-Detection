from django.core.management.base import BaseCommand

from fraud_app.ml import train_all_models


class Command(BaseCommand):
    help = "Train dan simpan model Random Forest ke file .pkl"

    def handle(self, *args, **options):
        payroll_result, procurement_result = train_all_models()
        self.stdout.write(
            self.style.SUCCESS(
                f"Payroll model saved to {payroll_result.model_path} | accuracy={payroll_result.accuracy}%"
            )
        )
        self.stdout.write(
            self.style.SUCCESS(
                f"Procurement model saved to {procurement_result.model_path} | accuracy={procurement_result.accuracy}%"
            )
        )
