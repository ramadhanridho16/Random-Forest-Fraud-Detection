from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import joblib
from django.conf import settings
from sklearn.ensemble import RandomForestClassifier
from sklearn.feature_extraction import DictVectorizer
from sklearn.metrics import accuracy_score, precision_score, recall_score
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline

from .models import PayrollRecord, ProcurementRecord


MODEL_DIR = Path(settings.BASE_DIR) / "ml_models"
PAYROLL_MODEL_PATH = MODEL_DIR / "payroll_random_forest.pkl"
PROCUREMENT_MODEL_PATH = MODEL_DIR / "procurement_random_forest.pkl"


@dataclass
class FraudPredictionResult:
    dataset_name: str
    total_rows: int
    train_rows: int
    test_rows: int
    accuracy: float
    precision: float
    recall: float
    fraud_predictions: int
    rows: list[dict]
    model_path: str


@dataclass
class SinglePrediction:
    predicted_fraud: bool
    fraud_probability: float
    model_path: str


def _build_pipeline(random_state: int) -> Pipeline:
    classifier = RandomForestClassifier(
        n_estimators=200,
        max_depth=10,
        random_state=random_state,
        class_weight="balanced",
    )
    return Pipeline(
        steps=[
            ("vectorizer", DictVectorizer(sparse=False)),
            ("classifier", classifier),
        ]
    )


def _collect_payroll_dataset() -> tuple[list[dict], list[int], list[dict]]:
    records = PayrollRecord.objects.select_related("employee", "employee__grade")

    feature_rows = []
    target_rows = []
    display_rows = []
    for record in records:
        feature_rows.append(
            {
                "department": record.employee.department,
                "position": record.employee.position,
                "grade": record.employee.grade.grade,
                "tenure_years": float(record.employee.tenure_years),
                "salary_system": record.salary_system,
                "salary_received": record.salary_received,
                "salary_difference": record.salary_difference,
                "checker_approved": int(record.checker_approved),
                "signer_approved": int(record.signer_approved),
            }
        )
        target_rows.append(int(record.fraud_flag))
        display_rows.append(
            {
                "record_id": record.employee.employee_id,
                "department": record.employee.department,
                "difference": record.salary_difference,
            }
        )
    return feature_rows, target_rows, display_rows


def _collect_procurement_dataset() -> tuple[list[dict], list[int], list[dict]]:
    records = ProcurementRecord.objects.select_related("employee", "employee__grade", "vendor")

    feature_rows = []
    target_rows = []
    display_rows = []
    for record in records:
        feature_rows.append(
            {
                "department": record.employee.department,
                "position": record.employee.position,
                "grade": record.employee.grade.grade,
                "vendor_bank": record.vendor.bank_name,
                "tenure_years": float(record.employee.tenure_years),
                "price_system": record.price_system,
                "price_actual": record.price_actual,
                "price_difference": record.price_difference,
                "account_mismatch_flag": int(record.account_mismatch_flag),
            }
        )
        target_rows.append(int(record.fraud_flag))
        display_rows.append(
            {
                "record_id": record.procurement_id,
                "department": record.employee.department,
                "difference": record.price_difference,
            }
        )
    return feature_rows, target_rows, display_rows


def _empty_result(dataset_name: str, model_path: Path) -> FraudPredictionResult:
    return FraudPredictionResult(
        dataset_name=dataset_name,
        total_rows=0,
        train_rows=0,
        test_rows=0,
        accuracy=0.0,
        precision=0.0,
        recall=0.0,
        fraud_predictions=0,
        rows=[],
        model_path=str(model_path),
    )


def _train_bundle(
    *,
    dataset_name: str,
    feature_rows: list[dict],
    target_rows: list[int],
    display_rows: list[dict],
    model_path: Path,
    random_state: int = 42,
) -> FraudPredictionResult:
    if len(feature_rows) < 10:
        result = _empty_result(dataset_name, model_path)
        _save_result(model_path, result)
        return result

    X_train, X_test, y_train, y_test, _display_train, display_test = train_test_split(
        feature_rows,
        target_rows,
        display_rows,
        test_size=0.2,
        random_state=random_state,
        stratify=target_rows,
    )

    model = _build_pipeline(random_state=random_state)
    model.fit(X_train, y_train)
    predictions = model.predict(X_test)
    probabilities = model.predict_proba(X_test)[:, 1]

    rows = []
    for meta, actual, predicted, probability in zip(
        display_test,
        y_test,
        predictions,
        probabilities,
    ):
        item = dict(meta)
        item["actual_fraud"] = bool(actual)
        item["predicted_fraud"] = bool(predicted)
        item["fraud_probability"] = round(float(probability) * 100, 2)
        rows.append(item)

    rows.sort(key=lambda item: item["fraud_probability"], reverse=True)

    result = FraudPredictionResult(
        dataset_name=dataset_name,
        total_rows=len(feature_rows),
        train_rows=len(X_train),
        test_rows=len(X_test),
        accuracy=round(accuracy_score(y_test, predictions) * 100, 2),
        precision=round(precision_score(y_test, predictions, zero_division=0) * 100, 2),
        recall=round(recall_score(y_test, predictions, zero_division=0) * 100, 2),
        fraud_predictions=int(sum(predictions)),
        rows=rows[:20],
        model_path=str(model_path),
    )
    _save_result(
        model_path,
        result,
        extra={
            "model": model,
            "random_state": random_state,
        },
    )
    return result


def _save_result(model_path: Path, result: FraudPredictionResult, extra: dict | None = None) -> None:
    MODEL_DIR.mkdir(parents=True, exist_ok=True)
    payload = {
        "dataset_name": result.dataset_name,
        "total_rows": result.total_rows,
        "train_rows": result.train_rows,
        "test_rows": result.test_rows,
        "accuracy": result.accuracy,
        "precision": result.precision,
        "recall": result.recall,
        "fraud_predictions": result.fraud_predictions,
        "rows": result.rows,
        "model_path": str(model_path),
    }
    if extra:
        payload.update(extra)
    joblib.dump(payload, model_path)


def _load_payload(model_path: Path) -> dict:
    return joblib.load(model_path)


def _load_result(model_path: Path) -> FraudPredictionResult:
    payload = _load_payload(model_path)
    return FraudPredictionResult(
        dataset_name=payload["dataset_name"],
        total_rows=payload["total_rows"],
        train_rows=payload["train_rows"],
        test_rows=payload["test_rows"],
        accuracy=payload["accuracy"],
        precision=payload["precision"],
        recall=payload["recall"],
        fraud_predictions=payload["fraud_predictions"],
        rows=payload["rows"],
        model_path=payload.get("model_path", str(model_path)),
    )


def _predict_single(model_path: Path, features: dict, retrain_fn) -> SinglePrediction:
    if not model_path.exists():
        retrain_fn(retrain=True)
    payload = _load_payload(model_path)
    model = payload.get("model")
    if model is None:
        retrain_fn(retrain=True)
        payload = _load_payload(model_path)
        model = payload["model"]
    predicted = bool(model.predict([features])[0])
    probability = round(float(model.predict_proba([features])[0][1]) * 100, 2)
    return SinglePrediction(predicted_fraud=predicted, fraud_probability=probability, model_path=str(model_path))


def get_payroll_prediction_result(retrain: bool = False) -> FraudPredictionResult:
    if PAYROLL_MODEL_PATH.exists() and not retrain:
        return _load_result(PAYROLL_MODEL_PATH)
    feature_rows, target_rows, display_rows = _collect_payroll_dataset()
    return _train_bundle(
        dataset_name="Payroll",
        feature_rows=feature_rows,
        target_rows=target_rows,
        display_rows=display_rows,
        model_path=PAYROLL_MODEL_PATH,
    )


def get_procurement_prediction_result(retrain: bool = False) -> FraudPredictionResult:
    if PROCUREMENT_MODEL_PATH.exists() and not retrain:
        return _load_result(PROCUREMENT_MODEL_PATH)
    feature_rows, target_rows, display_rows = _collect_procurement_dataset()
    return _train_bundle(
        dataset_name="Procurement",
        feature_rows=feature_rows,
        target_rows=target_rows,
        display_rows=display_rows,
        model_path=PROCUREMENT_MODEL_PATH,
    )


def predict_payroll_fraud(features: dict) -> SinglePrediction:
    return _predict_single(PAYROLL_MODEL_PATH, features, get_payroll_prediction_result)


def predict_procurement_fraud(features: dict) -> SinglePrediction:
    return _predict_single(PROCUREMENT_MODEL_PATH, features, get_procurement_prediction_result)


def train_all_models() -> tuple[FraudPredictionResult, FraudPredictionResult]:
    return get_payroll_prediction_result(retrain=True), get_procurement_prediction_result(retrain=True)
