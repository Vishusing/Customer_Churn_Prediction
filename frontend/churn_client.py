"""Field definitions, API calls and CSV validation for the Streamlit front end."""
from concurrent.futures import ThreadPoolExecutor

import pandas as pd
import requests

YES_NO = ["No", "Yes"]
ADDONS = {
    "OnlineSecurity": "Online security",
    "OnlineBackup": "Online backup",
    "DeviceProtection": "Device protection",
    "TechSupport": "Tech support",
    "StreamingTV": "Streaming TV",
    "StreamingMovies": "Streaming movies",
}
CONTRACTS = ["Month-to-month", "One year", "Two year"]
PAYMENTS = [
    "Electronic check",
    "Mailed check",
    "Bank transfer (automatic)",
    "Credit card (automatic)",
]
CHOICES = {
    "gender": ["Female", "Male"],
    "Partner": YES_NO,
    "Dependents": YES_NO,
    "PhoneService": YES_NO,
    "MultipleLines": ["No", "Yes", "No phone service"],
    "InternetService": ["DSL", "Fiber optic", "No"],
    **{field: ["No", "Yes", "No internet service"] for field in ADDONS},
    "Contract": CONTRACTS,
    "PaperlessBilling": YES_NO,
    "PaymentMethod": PAYMENTS,
}
NUMERIC = ["SeniorCitizen", "tenure", "MonthlyCharges", "TotalCharges"]
FIELDS = [
    "gender", "SeniorCitizen", "Partner", "Dependents", "tenure",
    "PhoneService", "MultipleLines", "InternetService", *ADDONS,
    "Contract", "PaperlessBilling", "PaymentMethod",
    "MonthlyCharges", "TotalCharges",
]
MAX_ROWS = 1000


def predict(api_url, customer, session=None):
    """Return (churn probability, predicted to churn) for one customer."""
    endpoint = api_url.rstrip("/")
    if not endpoint.endswith("/predict"):
        endpoint += "/predict"
    response = (session or requests).post(endpoint, json=customer, timeout=30)
    response.raise_for_status()
    result = response.json()
    return float(result["churn_probability"]), int(result["prediction"]) == 1


def predict_many(api_url, customers, on_progress=None):
    results = []
    with requests.Session() as session, ThreadPoolExecutor(max_workers=8) as pool:
        for result in pool.map(lambda c: predict(api_url, c, session), customers):
            results.append(result)
            if on_progress:
                on_progress(len(results) / len(customers))
    return results


def api_is_up(api_url):
    root = api_url.rstrip("/").removesuffix("/predict") + "/"
    try:
        return requests.get(root, timeout=3).ok
    except requests.RequestException:
        return False


def risk_band(probability, churns):
    if churns:
        return "High"
    return "Medium" if probability >= 0.30 else "Low"


def retention_options(customer):
    """Changes a retention team could offer, as (label, modified customer)."""
    options = []

    def add(label, **changes):
        options.append((label, {**customer, **changes}))

    if customer["Contract"] == "Month-to-month":
        add("Move to a one-year contract", Contract="One year")
    if customer["Contract"] != "Two year":
        add("Move to a two-year contract", Contract="Two year")
    if customer["InternetService"] != "No":
        for field in ("TechSupport", "OnlineSecurity", "OnlineBackup", "DeviceProtection"):
            if customer[field] == "No":
                add(f"Add {ADDONS[field].lower()}", **{field: "Yes"})
    if "automatic" not in customer["PaymentMethod"]:
        add("Switch to automatic bank transfer",
            PaymentMethod="Bank transfer (automatic)")
    return options


def validate_batch(frame):
    """Return (clean rows, problems). Rows are only usable if problems is empty."""
    missing = [f for f in FIELDS if f not in frame.columns]
    if missing:
        return None, [f"Missing columns: {', '.join(missing)}"]
    if frame.empty:
        return None, ["The file has no rows."]
    if len(frame) > MAX_ROWS:
        return None, [f"The file has {len(frame):,} rows; the limit is {MAX_ROWS:,}."]

    clean = frame[FIELDS].copy()
    problems = []

    def report(field, bad, expected):
        if bad.any():
            rows = ", ".join(str(i + 2) for i in bad.to_numpy().nonzero()[0][:5])
            problems.append(f"**{field}**: {int(bad.sum())} invalid value(s), "
                            f"line(s) {rows}. Expected {expected}.")

    for field, allowed in CHOICES.items():
        clean[field] = clean[field].astype("string").str.strip()
        report(field, ~clean[field].isin(allowed), " / ".join(allowed))

    # New customers often have a blank TotalCharges in Telco-style exports.
    blank_total = clean["TotalCharges"].astype("string").str.strip().fillna("") == ""
    new_customer = pd.to_numeric(clean["tenure"], errors="coerce") == 0
    clean["TotalCharges"] = clean["TotalCharges"].astype(object).mask(
        blank_total & new_customer, 0)

    for field in NUMERIC:
        values = pd.to_numeric(clean[field], errors="coerce")
        bad = values.isna() | (values < 0) | values.isin([float("inf")])
        if field == "SeniorCitizen":
            bad |= ~values.isin([0, 1])
        if field in ("SeniorCitizen", "tenure"):
            bad |= values.notna() & (values % 1 != 0)
        report(field, bad, "0 or 1" if field == "SeniorCitizen" else "a number, 0 or more")
        clean[field] = values

    if problems:
        return None, problems
    clean = clean.astype({"SeniorCitizen": int, "tenure": int})
    return clean.astype({f: str for f in CHOICES}), []
