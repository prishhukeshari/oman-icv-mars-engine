import re
import pandas as pd


HR_ALIASES = {
    "Emp_ID": ["emp_id", "emp id", "employee id", "staff id", "staff no", "badge", "emp code", "id"],
    "Civil_ID": ["civil_id", "civil id", "resident card", "national id", "id number", "omani id", "cid", "id no"],
    "Name": ["name", "employee name", "full name", "staff name", "worker name"],
    "Nationality": ["nationality", "nat", "origin", "citizen", "omani/expat", "status"],
    "Job_Tier": ["job_tier", "job tier", "tier", "designation", "grade", "role", "position", "level", "category"],
    "Contract_No": ["contract_no", "contract no", "contract", "project", "call off", "call-off", "wbs", "pdo"],
    "Hours_Worked": ["hours_worked", "hours worked", "total hours", "manhours", "man-hours", "worked hrs", "hours", "hrs"],
    "Monthly_Salary_OMR": ["monthly_salary_omr", "monthly salary", "gross salary", "total salary", "salary", "monthly pay", "basic + allowance", "pay"],
}

PROC_ALIASES = {
    "PO_Number": ["po_number", "po number", "po no", "lpo", "lpo no", "order no", "voucher", "ref"],
    "Vendor_Name": ["vendor_name", "vendor name", "supplier", "supplier name", "subcontractor", "party name", "vendor"],
    "JSRS_or_Cert_ID": ["jsrs_or_cert_id", "jsrs", "jsrs id", "jsrs no", "riyada", "cert", "certificate", "mio"],
    "Category": ["category", "spend type", "item type", "type", "goods/services", "nature"],
    "Vendor_Class": ["vendor_class", "vendor class", "icv class", "classification", "supplier type", "icv category", "class"],
    "Spend_OMR": ["spend_omr", "spend", "amount", "net amount", "po value", "total omr", "invoice value", "value", "total"],
}


def smart_read_excel(uploaded_file) -> pd.DataFrame:
    """Finds the true header row even if ERP export has 1-6 title/logo rows on top."""
    raw = pd.read_excel(uploaded_file, header=None)
    all_keywords = {kw for aliases in list(HR_ALIASES.values()) + list(PROC_ALIASES.values()) for kw in aliases}

    best_row = 0
    best_score = -1
    for idx in range(min(10, len(raw))):
        row_vals = [str(v).strip().lower() for v in raw.iloc[idx].tolist() if pd.notna(v)]
        score = sum(1 for val in row_vals if any(kw in val for kw in all_keywords))
        if score > best_score:
            best_score = score
            best_row = idx

    uploaded_file.seek(0)
    df = pd.read_excel(uploaded_file, header=best_row)
    df.columns = [str(c).strip() for c in df.columns]
    df = df.dropna(how="all").reset_index(drop=True)
    return df


def auto_guess_mapping(columns: list[str], alias_dict: dict[str, list[str]]) -> dict[str, str]:
    """Matches messy Excel column headers to standard engine fields."""
    mapping = {}
    used_cols = set()

    for target_field, aliases in alias_dict.items():
        matched = "(Not in file)"
        # Exact match first
        for col in columns:
            if col in used_cols:
                continue
            if col.strip().lower() in aliases:
                matched = col
                break
        # Partial match second
        if matched == "(Not in file)":
            for col in columns:
                if col in used_cols:
                    continue
                col_low = col.strip().lower()
                if any(alias in col_low for alias in aliases):
                    matched = col
                    break
        if matched != "(Not in file)":
            used_cols.add(matched)
        mapping[target_field] = matched

    return mapping


def _clean_omr_series(series: pd.Series) -> pd.Series:
    cleaned = series.astype(str).apply(lambda x: re.sub(r"[^\d.\-]", "", x))
    return pd.to_numeric(cleaned, errors="coerce").fillna(0.0)


def _normalize_nationality(val: str) -> str:
    v = str(val).strip().lower()
    if any(k in v for k in ["omani", "omn", "local", "national", "citizen"]):
        return "Omani"
    return "Expat"


def _normalize_category(val: str) -> str:
    v = str(val).strip().lower()
    if any(k in v for k in ["good", "material", "equip", "supply", "supplies", "spare", "pipe", "valve", "cable"]):
        return "Goods"
    return "Services"


def _normalize_vendor_class(val: str) -> str:
    v = str(val).strip().lower()
    if any(k in v for k in ["riyada", "sme"]):
        return "Riyada SME"
    if "lcc" in v or "community" in v:
        return "LCC"
    if any(k in v for k in ["made-in-oman", "made in oman", "mio", "factory", "manufactured"]):
        return "Made-in-Oman"
    if any(k in v for k in ["nrs", "omani", "local", "registered"]):
        return "NRS (Omani Registered)"
    return "FRS (Foreign)"


def normalize_hr_dataframe(raw_df: pd.DataFrame, mapping: dict[str, str]) -> pd.DataFrame:
    out = pd.DataFrame()
    n = len(raw_df)

    out["Emp_ID"] = raw_df[mapping["Emp_ID"]].astype(str) if mapping["Emp_ID"] != "(Not in file)" else [f"EMP-{i+1}" for i in range(n)]
    out["Civil_ID"] = raw_df[mapping["Civil_ID"]].astype(str) if mapping["Civil_ID"] != "(Not in file)" else [f"CID-{i+1}" for i in range(n)]
    out["Name"] = raw_df[mapping["Name"]].astype(str) if mapping["Name"] != "(Not in file)" else [f"Worker {i+1}" for i in range(n)]
    out["Nationality"] = raw_df[mapping["Nationality"]].apply(_normalize_nationality) if mapping["Nationality"] != "(Not in file)" else "Expat"
    out["Job_Tier"] = raw_df[mapping["Job_Tier"]].fillna("Field/Operations").astype(str) if mapping["Job_Tier"] != "(Not in file)" else "Field/Operations"
    out["Contract_No"] = raw_df[mapping["Contract_No"]].fillna("MAIN-CONTRACT").astype(str) if mapping["Contract_No"] != "(Not in file)" else "MAIN-CONTRACT"
    out["Hours_Worked"] = _clean_omr_series(raw_df[mapping["Hours_Worked"]]) if mapping["Hours_Worked"] != "(Not in file)" else 520.0
    out["Monthly_Salary_OMR"] = _clean_omr_series(raw_df[mapping["Monthly_Salary_OMR"]]) if mapping["Monthly_Salary_OMR"] != "(Not in file)" else 0.0

    return out


def normalize_proc_dataframe(raw_df: pd.DataFrame, mapping: dict[str, str]) -> pd.DataFrame:
    out = pd.DataFrame()
    n = len(raw_df)

    out["PO_Number"] = raw_df[mapping["PO_Number"]].astype(str) if mapping["PO_Number"] != "(Not in file)" else [f"PO-{i+1}" for i in range(n)]
    out["Vendor_Name"] = raw_df[mapping["Vendor_Name"]].astype(str) if mapping["Vendor_Name"] != "(Not in file)" else [f"Supplier {i+1}" for i in range(n)]
    out["JSRS_or_Cert_ID"] = raw_df[mapping["JSRS_or_Cert_ID"]].fillna("").astype(str) if mapping["JSRS_or_Cert_ID"] != "(Not in file)" else ""
    out["Category"] = raw_df[mapping["Category"]].apply(_normalize_category) if mapping["Category"] != "(Not in file)" else "Services"
    out["Vendor_Class"] = raw_df[mapping["Vendor_Class"]].apply(_normalize_vendor_class) if mapping["Vendor_Class"] != "(Not in file)" else "FRS (Foreign)"
    out["Spend_OMR"] = _clean_omr_series(raw_df[mapping["Spend_OMR"]]) if mapping["Spend_OMR"] != "(Not in file)" else 0.0

    return out