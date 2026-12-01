import os
import pandas as pd
import streamlit as st
from generate_sample_data import create_sample_files
from icv_engine import analyze_icv_compliance
from exporter import generate_mars_excel_report
from file_mapper import (
    HR_ALIASES,
    PROC_ALIASES,
    smart_read_excel,
    auto_guess_mapping,
    normalize_hr_dataframe,
    normalize_proc_dataframe,
)

st.set_page_config(page_title="Oman Oil & Gas ICV / MARS Compliance Engine", layout="wide")

st.title("🇴🇲 Oman Oil & Gas — ICV / MARS Pre-Submission Compliance Engine")
st.caption("Automated Quarterly MARS Validation (PDO / OQ / OXY / Oman LNG Standards) • Prevents Invoice Withholdings")

# Sidebar: Contractual ICV Plan Commitments
st.sidebar.header("📋 Contract ICV Plan Commitments")
target_icv = st.sidebar.slider("Committed Overall ICV Score (%)", 20.0, 70.0, 42.0, 0.5)
target_omanisation = st.sidebar.slider("Committed Omanisation Target (%)", 15.0, 80.0, 45.0, 1.0)
target_sme_lcc = st.sidebar.slider("Committed Riyada SME & LCC Target (%)", 5.0, 40.0, 20.0, 1.0)
quarterly_billing = st.sidebar.number_input(
    "Quarterly Contract Billing (OMR)", min_value=10000.0, value=350000.0, step=10000.0, format="%.3f"
)

st.sidebar.markdown("---")
st.sidebar.subheader("📂 Upload Contractor Q3 Ledgers")
hr_file = st.sidebar.file_uploader("1. HR Payroll & Timesheet (.xlsx)", type=["xlsx"])
proc_file = st.sidebar.file_uploader("2. Procurement & Subcontracting (.xlsx)", type=["xlsx"])

# Load uploaded (with smart auto-mapping) or sample data
if hr_file and proc_file:
    raw_hr = smart_read_excel(hr_file)
    raw_proc = smart_read_excel(proc_file)

    hr_guess = auto_guess_mapping(list(raw_hr.columns), HR_ALIASES)
    proc_guess = auto_guess_mapping(list(raw_proc.columns), PROC_ALIASES)

    with st.expander("🧭 Smart Column Auto-Mapper (Verify or Adjust ERP Headers)", expanded=False):
        m_col1, m_col2 = st.columns(2)
        hr_options = ["(Not in file)"] + list(raw_hr.columns)
        proc_options = ["(Not in file)"] + list(raw_proc.columns)

        hr_mapping = {}
        with m_col1:
            st.markdown("**HR Payroll Columns**")
            for field in HR_ALIASES.keys():
                default_idx = hr_options.index(hr_guess[field]) if hr_guess[field] in hr_options else 0
                hr_mapping[field] = st.selectbox(f"HR → {field}", hr_options, index=default_idx, key=f"hr_{field}")

        proc_mapping = {}
        with m_col2:
            st.markdown("**Procurement Ledger Columns**")
            for field in PROC_ALIASES.keys():
                default_idx = proc_options.index(proc_guess[field]) if proc_guess[field] in proc_options else 0
                proc_mapping[field] = st.selectbox(f"Proc → {field}", proc_options, index=default_idx, key=f"proc_{field}")

    hr_df = normalize_hr_dataframe(raw_hr, hr_mapping)
    proc_df = normalize_proc_dataframe(raw_proc, proc_mapping)
    st.success("✅ Auto-mapped & standardized real Omani contractor Excel sheets!")
else:
    if not os.path.exists("sample_data/hr_payroll_q3.xlsx"):
        create_sample_files()
    hr_df = pd.read_excel("sample_data/hr_payroll_q3.xlsx")
    proc_df = pd.read_excel("sample_data/procurement_ledger_q3.xlsx")
    st.warning("ℹ️ Showing Demo Data for an Omani Oilfield Contractor (Upload messy SAP/Oracle/Tally Excel files in the sidebar anytime).")

metrics, flags_df, tier_summary, clean_hr, clean_proc = analyze_icv_compliance(
    hr_df=hr_df,
    proc_df=proc_df,
    target_icv_pct=target_icv,
    target_omanisation_pct=target_omanisation,
    target_sme_lcc_pct=target_sme_lcc,
    quarterly_contract_billing_omr=quarterly_billing,
)

# --- TOP KPI METRICS ---
col1, col2, col3, col4 = st.columns(4)
col1.metric(
    "Actual ICV Score",
    f"{metrics['actual_icv_score_pct']:.2f}%",
    f"{metrics['actual_icv_score_pct'] - target_icv:+.2f}% vs Plan",
)
col2.metric(
    "Omanisation (Headcount)",
    f"{metrics['omanisation_hc_pct']:.2f}%",
    f"{metrics['omanisation_hc_pct'] - target_omanisation:+.2f}% vs Plan",
)
col3.metric(
    "Riyada SME & LCC Spend",
    f"{metrics['actual_sme_lcc_pct']:.2f}%",
    f"{metrics['actual_sme_lcc_pct'] - target_sme_lcc:+.2f}% vs Plan",
)

risk_omr = metrics["invoice_withholding_risk_omr"]
col4.metric(
    "Withholding Risk (OMR)",
    f"{risk_omr:,.3f}",
    f"+{metrics['effective_withholding_pct']:.2f}% Holdback" if risk_omr > 0 else "0.000 OMR Risk",
    delta_color="inverse" if risk_omr > 0 else "normal",
)

st.markdown("---")

# --- PRE-SUBMISSION MARS RED FLAGS ---
st.subheader("🚨 MARS Portal Pre-Submission Audit Alerts")
if flags_df.empty:
    st.success("🎉 Zero MARS audit flags detected! Ready for portal submission.")
else:
    st.dataframe(
        flags_df,
        use_container_width=True,
        hide_index=True,
        column_config={
            "Detail": st.column_config.TextColumn("Detail", width="large"),
            "Financial_Impact_OMR": st.column_config.NumberColumn("Impact (OMR)", format="%.3f"),
        },
    )

# --- INTERACTIVE PENALTY RECOVERY SIMULATOR ---
st.markdown("---")
st.subheader("🧮 Interactive 'Fix-It' Simulator (Eliminate Invoice Withholding Before Quarter Close)")
if metrics["sme_shortfall_omr"] > 0:
    st.error(
        f"⚠️ **Action Required:** You are short by **{metrics['sme_shortfall_omr']:,.3f} OMR** in Riyada SME / LCC spend, "
        f"exposing **{metrics['invoice_withholding_risk_omr']:,.3f} OMR** of upcoming invoices to operator withholding."
    )
    shift_omr = st.slider(
        "Simulate shifting Foreign (FRS) Spend to a JSRS-Certified Riyada SME / LCC (OMR):",
        min_value=0.0,
        max_value=float(max(50000.0, metrics["sme_shortfall_omr"] * 1.5)),
        value=float(metrics["sme_shortfall_omr"]),
        step=500.0,
    )
    new_sme_omr = metrics["sme_lcc_omr"] + shift_omr
    total_proc = clean_proc["Spend_OMR"].sum()
    new_sme_pct = (new_sme_omr / total_proc * 100) if total_proc > 0 else 0.0
    remaining_gap = max(0.0, target_sme_lcc - new_sme_pct)
    new_risk = quarterly_billing * (remaining_gap / 100.0)

    c1, c2 = st.columns(2)
    c1.metric("Simulated SME & LCC Spend %", f"{new_sme_pct:.2f}%", f"Target: {target_sme_lcc:.1f}%")
    c2.metric("New Invoice Withholding Risk", f"{new_risk:,.3f} OMR", f"Saved: {metrics['invoice_withholding_risk_omr'] - new_risk:,.3f} OMR")
else:
    st.success("✅ Your SME & LCC commitments are fully met! Zero invoice holdback risk.")

# --- PILLAR BREAKDOWN & DOWNLOAD ---
st.markdown("---")
left, right = st.columns(2)
with left:
    st.subheader("👷 Table B: Workforce Omanisation by Tier")
    st.dataframe(tier_summary, use_container_width=True, hide_index=True)

with right:
    st.subheader("🏭 Tables C & D: Procurement Classification")
    proc_summary = clean_proc.groupby(["Category", "Vendor_Class"], as_index=False)["Spend_OMR"].sum()
    st.dataframe(proc_summary, use_container_width=True, hide_index=True)

excel_bytes = generate_mars_excel_report(metrics, flags_df, clean_hr, clean_proc)
st.download_button(
    label="📥 Download MARS-Ready 4-Sheet ICV Audit Report (.xlsx)",
    data=excel_bytes,
    file_name="MARS_ICV_Compliance_Report_Q3.xlsx",
    mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    type="primary",
)