import io
import pandas as pd


def generate_mars_excel_report(metrics: dict, flags_df: pd.DataFrame, hr_df: pd.DataFrame, proc_df: pd.DataFrame) -> bytes:
    output = io.BytesIO()

    with pd.ExcelWriter(output, engine="xlsxwriter") as writer:
        workbook = writer.book

        # Formats
        header_fmt = workbook.add_format({"bold": True, "bg_color": "#0F3D3E", "font_color": "#FFFFFF", "border": 1})
        omr_fmt = workbook.add_format({"num_format": '#,##0.000 "OMR"', "border": 1})
        pct_fmt = workbook.add_format({"num_format": "0.00%", "border": 1})
        alert_fmt = workbook.add_format({"bold": True, "bg_color": "#FDECEA", "font_color": "#B71C1C", "border": 1})
        ok_fmt = workbook.add_format({"bold": True, "bg_color": "#E8F5E9", "font_color": "#1B5E20", "border": 1})
        cell_fmt = workbook.add_format({"border": 1})

        # --- SHEET 1: Executive ICV Scorecard ---
        scorecard_rows = [
            ["Overall ICV Score (%)", metrics["target_icv_pct"] / 100, metrics["actual_icv_score_pct"] / 100, "PASS" if metrics["actual_icv_score_pct"] >= metrics["target_icv_pct"] else "ACTION REQUIRED"],
            ["Workforce Omanisation (Headcount %)", metrics["target_omanisation_pct"] / 100, metrics["omanisation_hc_pct"] / 100, "PASS" if metrics["omanisation_hc_pct"] >= metrics["target_omanisation_pct"] else "SHORTFALL"],
            ["Riyada SME & LCC Spend (%)", metrics["target_sme_lcc_pct"] / 100, metrics["actual_sme_lcc_pct"] / 100, "PASS" if metrics["actual_sme_lcc_pct"] >= metrics["target_sme_lcc_pct"] else "WITHHOLDING RISK"],
            ["Made-in-Oman Goods (%)", 0.30, metrics["mio_goods_pct"] / 100, "INFO"],
            ["Local Services Spend (%)", 0.65, metrics["local_services_pct"] / 100, "INFO"],
        ]
        sc_df = pd.DataFrame(scorecard_rows, columns=["MARS ICV Metric", "Committed Plan", "Q3 Actual", "Compliance Status"])
        sc_df.to_excel(writer, sheet_name="Executive_ICV_Scorecard", index=False, startrow=1)

        ws1 = writer.sheets["Executive_ICV_Scorecard"]
        ws1.write(0, 0, "OMAN OIL & GAS - MARS QUARTERLY ICV COMPLIANCE SCORECARD", header_fmt)
        for col_idx, col_name in enumerate(sc_df.columns):
            ws1.write(1, col_idx, col_name, header_fmt)

        for r_idx, row in enumerate(scorecard_rows, start=2):
            ws1.write(r_idx, 0, row[0], cell_fmt)
            ws1.write(r_idx, 1, row[1], pct_fmt)
            ws1.write(r_idx, 2, row[2], pct_fmt)
            status_style = ok_fmt if row[3] in ["PASS", "INFO"] else alert_fmt
            ws1.write(r_idx, 3, row[3], status_style)

        # Financial Summary Block
        ws1.write(9, 0, "Total Retained In-Country Value (OMR)", header_fmt)
        ws1.write(9, 1, metrics["total_retained_icv_omr"], omr_fmt)
        ws1.write(10, 0, "SME / LCC Spend Shortfall to Clear Penalty (OMR)", header_fmt)
        ws1.write(10, 1, metrics["sme_shortfall_omr"], omr_fmt)
        ws1.write(11, 0, "Estimated Invoice Withholding Risk (OMR)", header_fmt)
        ws1.write(11, 1, metrics["invoice_withholding_risk_omr"], alert_fmt if metrics["invoice_withholding_risk_omr"] > 0 else ok_fmt)
        ws1.set_column("A:D", 32)

        # --- SHEET 2: MARS Table B (Workforce) ---
        hr_df.to_excel(writer, sheet_name="MARS_Table_B_Workforce", index=False)
        ws2 = writer.sheets["MARS_Table_B_Workforce"]
        for col_idx, col_name in enumerate(hr_df.columns):
            ws2.write(0, col_idx, col_name, header_fmt)
        ws2.set_column("A:I", 20)

        # --- SHEET 3: MARS Tables C & D (Procurement) ---
        proc_df.to_excel(writer, sheet_name="MARS_Table_CD_Procurement", index=False)
        ws3 = writer.sheets["MARS_Table_CD_Procurement"]
        for col_idx, col_name in enumerate(proc_df.columns):
            ws3.write(0, col_idx, col_name, header_fmt)
        ws3.set_column("A:F", 24)

        # --- SHEET 4: Pre-Submission Audit Red Flags ---
        if not flags_df.empty:
            flags_df.to_excel(writer, sheet_name="Audit_Red_Flags", index=False)
            ws4 = writer.sheets["Audit_Red_Flags"]
            for col_idx, col_name in enumerate(flags_df.columns):
                ws4.write(0, col_idx, col_name, header_fmt)
            ws4.set_column("A:E", 32)

    return output.getvalue()