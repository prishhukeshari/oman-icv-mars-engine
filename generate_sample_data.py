import os
import pandas as pd


def create_sample_files():
    os.makedirs("sample_data", exist_ok=True)

    # 1. Realistic Q3 HR Payroll & Timesheet Dump (MARS Table B Input)
    hr_data = [
        {"Emp_ID": "OM-101", "Civil_ID": "10482910", "Name": "Salim Al-Harthy", "Nationality": "Omani", "Job_Tier": "Management", "Contract_No": "PDO-C31-884", "Hours_Worked": 520, "Monthly_Salary_OMR": 1650.000},
        {"Emp_ID": "OM-102", "Civil_ID": "11920344", "Name": "Fatma Al-Balushi", "Nationality": "Omani", "Job_Tier": "Engineering/Technical", "Contract_No": "PDO-C31-884", "Hours_Worked": 520, "Monthly_Salary_OMR": 1150.000},
        {"Emp_ID": "OM-103", "Civil_ID": "12849201", "Name": "Mohammed Al-Hinai", "Nationality": "Omani", "Job_Tier": "Skilled/HSE", "Contract_No": "PDO-C31-884", "Hours_Worked": 540, "Monthly_Salary_OMR": 720.000},
        # Deliberate MARS Trap: Same Civil_ID billed 100% on two contracts (Double Counting!)
        {"Emp_ID": "OM-103B", "Civil_ID": "12849201", "Name": "Mohammed Al-Hinai", "Nationality": "Omani", "Job_Tier": "Skilled/HSE", "Contract_No": "OQ-MNT-402", "Hours_Worked": 480, "Monthly_Salary_OMR": 720.000},
        {"Emp_ID": "OM-104", "Civil_ID": "13940211", "Name": "Tariq Al-Maskari", "Nationality": "Omani", "Job_Tier": "Skilled/HSE", "Contract_No": "PDO-C31-884", "Hours_Worked": 520, "Monthly_Salary_OMR": 680.000},
        {"Emp_ID": "EX-201", "Civil_ID": "88492011", "Name": "Rajesh Nair", "Nationality": "Expat", "Job_Tier": "Engineering/Technical", "Contract_No": "PDO-C31-884", "Hours_Worked": 560, "Monthly_Salary_OMR": 1300.000},
        {"Emp_ID": "EX-202", "Civil_ID": "89201922", "Name": "Imran Khan", "Nationality": "Expat", "Job_Tier": "Skilled/HSE", "Contract_No": "PDO-C31-884", "Hours_Worked": 580, "Monthly_Salary_OMR": 550.000},
        {"Emp_ID": "EX-203", "Civil_ID": "90128341", "Name": "Sunil Kumar", "Nationality": "Expat", "Job_Tier": "Unskilled", "Contract_No": "PDO-C31-884", "Hours_Worked": 600, "Monthly_Salary_OMR": 320.000},
        {"Emp_ID": "EX-204", "Civil_ID": "91203941", "Name": "Ahmed Hassan", "Nationality": "Expat", "Job_Tier": "Unskilled", "Contract_No": "PDO-C31-884", "Hours_Worked": 600, "Monthly_Salary_OMR": 340.000},
        {"Emp_ID": "EX-205", "Civil_ID": "92019283", "Name": "Vikram Singh", "Nationality": "Expat", "Job_Tier": "Skilled/HSE", "Contract_No": "PDO-C31-884", "Hours_Worked": 550, "Monthly_Salary_OMR": 580.000},
    ]

    # 2. Realistic Q3 Procurement & Subcontracting Ledger (MARS Tables C & D Input)
    procurement_data = [
        {"PO_Number": "PO-2026-901", "Vendor_Name": "Oman Cables Industry SAOG", "JSRS_or_Cert_ID": "MIO-44102", "Category": "Goods", "Vendor_Class": "Made-in-Oman", "Spend_OMR": 42500.000},
        {"PO_Number": "PO-2026-902", "Vendor_Name": "Sohar Industrial Valves LLC", "JSRS_or_Cert_ID": "", "Category": "Goods", "Vendor_Class": "Made-in-Oman", "Spend_OMR": 18200.000},  # Missing MIO Cert!
        {"PO_Number": "PO-2026-903", "Vendor_Name": "Houston Downhole Tools Inc", "JSRS_or_Cert_ID": "FRS-99210", "Category": "Goods", "Vendor_Class": "FRS (Foreign)", "Spend_OMR": 64000.000},
        {"PO_Number": "PO-2026-904", "Vendor_Name": "Al-Wusta Desert Logistics (LCC)", "JSRS_or_Cert_ID": "JSRS-LCC-771", "Category": "Services", "Vendor_Class": "LCC", "Spend_OMR": 21000.000},
        {"PO_Number": "PO-2026-905", "Vendor_Name": "Nizwa Technical Inspection SME", "JSRS_or_Cert_ID": "", "Category": "Services", "Vendor_Class": "Riyada SME", "Spend_OMR": 14500.000},  # Missing Riyada Card ID!
        {"PO_Number": "PO-2026-906", "Vendor_Name": "Muscat Heavy Equipment Co.", "JSRS_or_Cert_ID": "JSRS-NRS-330", "Category": "Services", "Vendor_Class": "NRS (Omani Registered)", "Spend_OMR": 55000.000},
        {"PO_Number": "PO-2026-907", "Vendor_Name": "EuroSpec Calibration GmbH", "JSRS_or_Cert_ID": "FRS-88104", "Category": "Services", "Vendor_Class": "FRS (Foreign)", "Spend_OMR": 34800.000},
    ]

    pd.DataFrame(hr_data).to_excel("sample_data/hr_payroll_q3.xlsx", index=False)
    pd.DataFrame(procurement_data).to_excel("sample_data/procurement_ledger_q3.xlsx", index=False)
    print("✅ Sample Omani Oil & Gas Q3 files created inside 'sample_data/'!")


if __name__ == "__main__":
    create_sample_files()