import os
from pathlib import Path

import pandas as pd
import requests
import streamlit as st
from dotenv import load_dotenv

import churn_client as cc

st.set_page_config(page_title="Churn Desk", page_icon="📉", layout="wide")

load_dotenv(Path(__file__).resolve().parent.parent / ".env")
API_URL = os.getenv("API_URL", "http://127.0.0.1:8000/predict")

st.markdown("""
<style>
.block-container {padding-top: 2rem; max-width: 1200px;}
.result {background:#fff; border:1px solid #E3E5F0; border-left:6px solid var(--c);
         border-radius:14px; padding:20px 22px;}
.result .score {font-size:3.4rem; font-weight:700; line-height:1.05; color:var(--c);}
.result .band {font-weight:600; font-size:1.05rem;}
.result .note {color:#5B6078; font-size:.9rem;}
.track {position:relative; height:10px; border-radius:5px; background:#ECEEF6; margin:14px 0 6px;}
.fill {height:100%; border-radius:5px; background:var(--c);}
.cut {position:absolute; left:50%; top:-4px; height:18px; width:2px; background:#171A2B;}
</style>
""", unsafe_allow_html=True)

COLORS = {"Low": "#14804A", "Medium": "#A15C00", "High": "#C0362C"}

PROFILES = {
    "New fiber customer": dict(
        gender="Female", senior=False, partner=False, dependents=False, tenure=2,
        phone=True, lines="No", internet="Fiber optic", addons=[],
        contract="Month-to-month", paperless=True, payment="Electronic check",
        monthly=75.0),
    "Loyal family": dict(
        gender="Male", senior=False, partner=True, dependents=True, tenure=60,
        phone=True, lines="Yes", internet="DSL",
        addons=["OnlineSecurity", "OnlineBackup", "TechSupport", "DeviceProtection"],
        contract="Two year", paperless=False, payment="Credit card (automatic)",
        monthly=80.0),
    "Phone only": dict(
        gender="Male", senior=True, partner=False, dependents=False, tenure=18,
        phone=True, lines="No", internet="No", addons=[],
        contract="One year", paperless=False, payment="Mailed check",
        monthly=20.0),
}


def load_profile(name):
    p = PROFILES[name]
    for key, value in p.items():
        if key == "addons":
            for field in cc.ADDONS:
                st.session_state[f"addon_{field}"] = field in value
        else:
            st.session_state[key] = value
    st.session_state["auto_total"] = True


if "tenure" not in st.session_state:
    load_profile("New fiber customer")
    st.session_state["total"] = 150.0


def customer_form():
    st.caption("Start from an example, then adjust.")
    for column, name in zip(st.columns(len(PROFILES)), PROFILES):
        column.button(name, on_click=load_profile, args=(name,), width="stretch")

    with st.container(border=True):
        st.markdown("**Account**")
        a, b = st.columns(2)
        tenure = a.slider("Months as a customer", 0, 100, key="tenure")
        monthly = b.number_input("Monthly charges", 0.0, step=5.0, key="monthly")
        contract = st.radio("Contract", cc.CONTRACTS, horizontal=True, key="contract")
        payment = a.selectbox("Payment method", cc.PAYMENTS, key="payment")
        auto = b.toggle("Estimate total charges", key="auto_total",
                        help="Months multiplied by the monthly charge.")
        if auto:
            st.session_state["total"] = round(tenure * monthly, 2)
        total = b.number_input("Total charges", 0.0, key="total", disabled=auto)
        paperless = a.toggle("Paperless billing", key="paperless")

    with st.container(border=True):
        st.markdown("**Services**")
        a, b = st.columns(2)
        internet = a.radio("Internet", ["DSL", "Fiber optic", "No"],
                           horizontal=True, key="internet")
        phone = b.toggle("Phone service", key="phone")
        if phone:
            lines = b.radio("Multiple lines", cc.YES_NO, horizontal=True, key="lines")
        else:
            lines = "No phone service"
        addons = {field: "No internet service" for field in cc.ADDONS}
        if internet != "No":
            columns = st.columns(3)
            for i, (field, label) in enumerate(cc.ADDONS.items()):
                on = columns[i % 3].checkbox(label, key=f"addon_{field}")
                addons[field] = "Yes" if on else "No"
        else:
            st.caption("Internet add-ons don't apply without internet service.")

    with st.container(border=True):
        st.markdown("**Customer**")
        a, b = st.columns(2)
        gender = a.radio("Gender", ["Female", "Male"], horizontal=True, key="gender")
        senior = b.toggle("Senior citizen", key="senior")
        partner = b.toggle("Has a partner", key="partner")
        dependents = b.toggle("Has dependents", key="dependents")

    yn = lambda flag: "Yes" if flag else "No"
    return {
        "gender": gender, "SeniorCitizen": int(senior), "Partner": yn(partner),
        "Dependents": yn(dependents), "tenure": int(tenure), "PhoneService": yn(phone),
        "MultipleLines": lines, "InternetService": internet, **addons,
        "Contract": contract, "PaperlessBilling": yn(paperless),
        "PaymentMethod": payment, "MonthlyCharges": float(monthly),
        "TotalCharges": float(total),
    }


def result_card(probability, churns):
    band = cc.risk_band(probability, churns)
    verdict = "Likely to churn" if churns else "Likely to stay"
    st.markdown(f"""
<div class="result" style="--c:{COLORS[band]}">
  <div class="band">{band} risk · {verdict}</div>
  <div class="score">{probability:.0%}</div>
  <div class="track"><div class="fill" style="width:{probability:.1%}"></div>
  <div class="cut"></div></div>
  <div class="note">Churn score from the model. The line marks the 50% decision point.</div>
</div>""", unsafe_allow_html=True)


def show_options(probability, options):
    st.markdown("#### What could lower the risk")
    better = sorted((o for o in options if probability - o[1] >= 0.01),
                    key=lambda o: o[1])
    if not better:
        st.info("None of the standard offers lowers this score by a point or more.")
        return
    for label, new_probability, churns in better:
        with st.container(border=True):
            a, b = st.columns([3, 1.3])
            a.markdown(f"**{label}**")
            a.caption("Now likely to stay" if not churns else "Still likely to churn")
            b.metric("Score", f"{new_probability:.0%}",
                     f"{(new_probability - probability) * 100:+.0f} pts",
                     delta_color="inverse", label_visibility="collapsed")
    st.caption("Each offer is scored on its own, with charges unchanged. These show how "
               "the model responds, not proof that an offer will keep the customer.")


def single_view():
    left, right = st.columns([1.5, 1], gap="large")
    with left:
        customer = customer_form()
    with right:
        clicked = st.button("Assess churn risk", type="primary", width="stretch")
        if clicked:
            st.session_state.pop("assessment", None)
            try:
                with st.spinner("Scoring customer and offers..."):
                    offers = cc.retention_options(customer)
                    scores = cc.predict_many(API_URL, [customer] + [c for _, c in offers])
                st.session_state["assessment"] = {
                    "customer": customer,
                    "base": scores[0],
                    "options": [(label, *s) for (label, _), s in zip(offers, scores[1:])],
                }
            except requests.RequestException as error:
                st.error("Couldn't reach the prediction service. Check that the API "
                         "is running, then try again.")
                with st.expander("Technical details"):
                    st.code(str(error))
            except (KeyError, ValueError, TypeError):
                st.error("The API replied in an unexpected format.")

        saved = st.session_state.get("assessment")
        if not saved:
            st.info("Fill in the customer's details, then select **Assess churn risk**.")
        elif saved["customer"] != customer:
            st.warning("Details have changed. Assess again to update the result.")
        else:
            result_card(*saved["base"])
            show_options(saved["base"][0], saved["options"])


def batch_view():
    st.markdown("#### Score a list of customers")
    st.caption(f"Upload a CSV with up to {cc.MAX_ROWS:,} rows. Extra columns, "
               "such as customerID, are kept in the results.")
    example = pd.DataFrame([{
        "customerID": "EXAMPLE-1", "gender": "Female", "SeniorCitizen": 0,
        "Partner": "No", "Dependents": "No", "tenure": 2, "PhoneService": "Yes",
        "MultipleLines": "No", "InternetService": "Fiber optic",
        **{f: "No" for f in cc.ADDONS}, "Contract": "Month-to-month",
        "PaperlessBilling": "Yes", "PaymentMethod": "Electronic check",
        "MonthlyCharges": 75.0, "TotalCharges": 150.0}])
    st.download_button("Download CSV template", example.to_csv(index=False),
                       "churn_template.csv", "text/csv")

    upload = st.file_uploader("Customer CSV", type="csv")
    if upload is None:
        return
    try:
        frame = pd.read_csv(upload)
    except (ValueError, UnicodeDecodeError) as error:
        st.error(f"Couldn't read this file as CSV: {error}")
        return

    clean, problems = cc.validate_batch(frame)
    if problems:
        st.error("Fix these before scoring:\n\n" + "\n".join(f"- {p}" for p in problems))
        return

    if st.button(f"Score {len(clean):,} customers", type="primary"):
        st.session_state.pop("batch", None)
        bar = st.progress(0.0, "Scoring...")
        try:
            scores = cc.predict_many(API_URL, clean.to_dict("records"),
                                     lambda done: bar.progress(done, "Scoring..."))
        except (requests.RequestException, KeyError, ValueError, TypeError) as error:
            st.error(f"Scoring stopped: {error}")
            return
        finally:
            bar.empty()
        output = frame.copy()
        output["churn_score"] = [p for p, _ in scores]
        output["predicted_churn"] = ["Yes" if c else "No" for _, c in scores]
        output["risk"] = [cc.risk_band(p, c) for p, c in scores]
        st.session_state["batch"] = (upload.file_id, output)

    saved = st.session_state.get("batch")
    if not saved or saved[0] != upload.file_id:
        return
    output = saved[1].sort_values("churn_score", ascending=False)

    a, b, c = st.columns(3)
    at_risk = output["predicted_churn"] == "Yes"
    a.metric("Likely to churn", f"{int(at_risk.sum()):,}", border=True)
    b.metric("Share of list", f"{at_risk.mean():.0%}", border=True)
    c.metric("Monthly charges at risk",
             f"{pd.to_numeric(output.loc[at_risk, 'MonthlyCharges']).sum():,.0f}",
             border=True)

    bands = st.multiselect("Show risk levels", ["High", "Medium", "Low"],
                           default=["High", "Medium", "Low"])
    shown = output[output["risk"].isin(bands)]
    first = [c for c in ("customerID", "churn_score", "risk") if c in shown.columns]
    st.dataframe(
        shown[first + [c for c in shown.columns if c not in first]],
        hide_index=True, width="stretch",
        column_config={"churn_score": st.column_config.ProgressColumn(
            "Churn score", min_value=0.0, max_value=1.0, format="percent")})

    # Stop spreadsheet apps from treating uploaded text as a formula.
    export = shown.map(lambda v: "'" + v if isinstance(v, str)
                       and v.startswith(("=", "+", "-", "@", "\t", "\r")) else v)
    st.download_button("Download results", export.to_csv(index=False),
                       "churn_scores.csv", "text/csv")


title, status = st.columns([4, 1])
title.title("Churn Desk")
title.caption("Spot customers likely to leave, and see what might keep them.")
if cc.api_is_up(API_URL):
    status.markdown(":green-badge[● Prediction service online]")
else:
    status.markdown(":red-badge[● Prediction service offline]")

one, many = st.tabs(["One customer", "Many customers"])
with one:
    single_view()
with many:
    batch_view()
