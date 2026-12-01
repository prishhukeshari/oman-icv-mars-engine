import pandas as pd


def analyze_icv_compliance(
    hr_df: pd.DataFrame,
    proc_df: pd.DataFrame,
    target_icv_pct: float = 42.0,
    target_omanisation_pct: float = 45.0,
    target_sme_lcc_pct: float = 20.0,
    quarterly_contract_billing_omr: float = 350000.000,
):
    hr = hr_df.copy()
    proc = proc_df.copy()

    # Clean strings
    hr["Civil_ID"] = hr["Civil_ID"].astype(str).str.strip()
    hr["Nationality"] = hr["Nationality"].astype(str).str.strip()
    proc["Vendor_Class"] = proc["Vendor_Class"].astype(str).str.strip()
    proc["Category"] = proc["Category"].astype(str).str.strip()
    proc["JSRS_or_Cert_ID"] = proc["JSRS_or_Cert_ID"].fillna("").astype(str).str.strip()

    # Quarterly Payroll = Monthly * 3
    hr["Quarterly_Payroll_OMR"] = pd.to_numeric(hr["Monthly_Salary_OMR"], errors="coerce").fillna(0) * 3
    hr["Hours_Worked"] = pd.to_numeric(hr["Hours_Worked"], errors="coerce").fillna(0)
    proc["Spend_OMR"] = pd.to_numeric(proc["Spend_OMR"], errors="coerce").fillna(0)

    audit_flags = []

    # --- AUDIT CHECK 1: Duplicate Omani Civil IDs across contracts (MARS Rejection Trigger) ---
    omani_hr = hr[hr["Nationality"].str.lower() == "omani"]
    civ_counts = omani_hr.groupby("Civil_ID").agg(
        Name=("Name", "first"),
        Occurrences=("Contract_No", "count"),
        Contracts=("Contract_No", lambda x: ", ".join(x.unique())),
        Total_Hours=("Hours_Worked", "sum"),
    ).reset_index()

    dup_civs = civ_counts[(civ_counts["Occurrences"] > 1) | (civ_counts["Total_Hours"] > 624)]
    for _, row in dup_civs.iterrows():
        audit_flags.append({
            "Severity": "CRITICAL (MARS Reject)",
            "Rule": "Omani Civil ID Double-Counting",
            "Entity": f"{row['Name']} (Civil ID: {row['Civil_ID']})",
            "Detail": f"Billed {row['Total_Hours']} hrs across [{row['Contracts']}]. MARS rejects duplicate national man-hours.",
            "Financial_Impact_OMR": 0.000,
        })

    # --- AUDIT CHECK 2: Missing JSRS / Riyada / Made-in-Oman Certificates ---
    cert_required_classes = ["Made-in-Oman", "Riyada SME", "LCC"]
    missing_certs = proc[
        (proc["Vendor_Class"].isin(cert_required_classes)) & (proc["JSRS_or_Cert_ID"] == "")
    ]
    for _, row in missing_certs.iterrows():
        audit_flags.append({
            "Severity": "HIGH (Audit Disallowance)",
            "Rule": f"Missing {row['Vendor_Class']} Certificate / JSRS ID",
            "Entity": f"{row['Vendor_Name']} ({row['PO_Number']})",
            "Detail": f"Spend of {row['Spend_OMR']:,.3f} OMR will be downgraded to 0% ICV credit without valid certificate.",
            "Financial_Impact_OMR": round(row["Spend_OMR"], 3),
        })

    # --- AUDIT CHECK 3: High Foreign Spend (FRS) Leakage ---
    frs_rows = proc[proc["Vendor_Class"].str.startswith("FRS")]
    for _, row in frs_rows.iterrows():
        audit_flags.append({
            "Severity": "ADVISORY (ICV Leakage)",
            "Rule": "Foreign Registered Supplier (FRS) Spend",
            "Entity": f"{row['Vendor_Name']} ({row['PO_Number']})",
            "Detail": f"{row['Spend_OMR']:,.3f} OMR yields 0% ICV. Evaluate Omani NRS / Riyada alternatives.",
            "Financial_Impact_OMR": round(row["Spend_OMR"], 3),
        })

    # --- PILLAR CALCULATIONS ---
    # 1. Workforce Omanisation (Headcount & Payroll)
    total_headcount = len(hr)
    omani_headcount = len(omani_hr)
    omanisation_hc_pct = (omani_headcount / total_headcount * 100) if total_headcount > 0 else 0.0

    total_payroll_omr = hr["Quarterly_Payroll_OMR"].sum()
    omani_payroll_omr = omani_hr["Quarterly_Payroll_OMR"].sum()
    omanisation_spend_pct = (omani_payroll_omr / total_payroll_omr * 100) if total_payroll_omr > 0 else 0.0

    # Tier breakdown
    tier_summary = hr.groupby(["Job_Tier", "Nationality"]).agg(
        Headcount=("Emp_ID", "count"),
        Quarterly_Spend_OMR=("Quarterly_Payroll_OMR", "sum")
    ).reset_index()

    # 2. Goods & Services Procurement
    total_proc_omr = proc["Spend_OMR"].sum()
    goods_df = proc[proc["Category"].str.lower() == "goods"]
    services_df = proc[proc["Category"].str.lower() == "services"]

    total_goods_omr = goods_df["Spend_OMR"].sum()
    mio_goods_omr = goods_df[goods_df["Vendor_Class"] == "Made-in-Oman"]["Spend_OMR"].sum()
    mio_goods_pct = (mio_goods_omr / total_goods_omr * 100) if total_goods_omr > 0 else 0.0

    total_services_omr = services_df["Spend_OMR"].sum()
    local_services_omr = services_df[
        services_df["Vendor_Class"].isin(["NRS (Omani Registered)", "Riyada SME", "LCC"])
    ]["Spend_OMR"].sum()
    local_services_pct = (local_services_omr / total_services_omr * 100) if total_services_omr > 0 else 0.0

    # 3. SME & LCC Mandatory Obligation % (of Total Procurement Spend)
    sme_lcc_omr = proc[proc["Vendor_Class"].isin(["Riyada SME", "LCC"])]["Spend_OMR"].sum()
    actual_sme_lcc_pct = (sme_lcc_omr / total_proc_omr * 100) if total_proc_omr > 0 else 0.0

    # 4. Overall Retained ICV Value & Score %
    total_retained_icv_omr = omani_payroll_omr + mio_goods_omr + local_services_omr
    total_contract_spend_omr = total_payroll_omr + total_proc_omr
    actual_icv_score_pct = (
        (total_retained_icv_omr / total_contract_spend_omr * 100)
        if total_contract_spend_omr > 0
        else 0.0
    )

    # 5. Invoice Withholding / Penalty Risk Calculation (OMR)
    sme_gap_pct = max(0.0, target_sme_lcc_pct - actual_sme_lcc_pct)
    icv_gap_pct = max(0.0, target_icv_pct - actual_icv_score_pct)
    effective_withholding_pct = max(sme_gap_pct, icv_gap_pct)
    invoice_withholding_risk_omr = round(quarterly_contract_billing_omr * (effective_withholding_pct / 100.0), 3)

    # Exact OMR shift needed to clear SME/LCC gap
    required_sme_omr = (target_sme_lcc_pct / 100.0) * total_proc_omr
    sme_shortfall_omr = max(0.0, round(required_sme_omr - sme_lcc_omr, 3))

    metrics = {
        "actual_icv_score_pct": round(actual_icv_score_pct, 2),
        "target_icv_pct": target_icv_pct,
        "omanisation_hc_pct": round(omanisation_hc_pct, 2),
        "omanisation_spend_pct": round(omanisation_spend_pct, 2),
        "target_omanisation_pct": target_omanisation_pct,
        "mio_goods_pct": round(mio_goods_pct, 2),
        "local_services_pct": round(local_services_pct, 2),
        "actual_sme_lcc_pct": round(actual_sme_lcc_pct, 2),
        "target_sme_lcc_pct": target_sme_lcc_pct,
        "total_retained_icv_omr": round(total_retained_icv_omr, 3),
        "total_contract_spend_omr": round(total_contract_spend_omr, 3),
        "sme_lcc_omr": round(sme_lcc_omr, 3),
        "sme_shortfall_omr": sme_shortfall_omr,
        "effective_withholding_pct": round(effective_withholding_pct, 2),
        "invoice_withholding_risk_omr": invoice_withholding_risk_omr,
    }

    return metrics, pd.DataFrame(audit_flags), tier_summary, hr, proc