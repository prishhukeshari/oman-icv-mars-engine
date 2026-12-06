import csv
import os
import random
import smtplib
import time
from datetime import datetime, timezone, timedelta
from email.message import EmailMessage

CSV_FILE = "oman_contractors.csv"
LIVE_APP_URL = "https://oman-icv-mars-engine-u5pr34zr95tdkenmfmimby.streamlit.app"
SENDER_NAME = "Priyansh"
DAILY_LIMIT = 20  # Safe daily limit (after 5 days you can raise to 35-40)


def is_oman_weekend() -> bool:
    # Oman Time = UTC + 4 | Working week: Sunday (6) to Thursday (3)
    oman_now = datetime.now(timezone.utc) + timedelta(hours=4)
    # Python weekday(): Monday=0 ... Friday=4, Saturday=5, Sunday=6
    return oman_now.weekday() in (4, 5)


def build_email(to_email: str, company: str, contact_name: str, sender_email: str) -> EmailMessage:
    msg = EmailMessage()
    msg["From"] = f"{SENDER_NAME} | Oman ICV & MARS Desk <{sender_email}>"
    msg["To"] = to_email
    msg["Subject"] = f"Preventing Q4 MARS rejection & OMR invoice holdbacks at {company}"

    greeting_name = contact_name if contact_name and contact_name != "ICV & Procurement Team" else "Team"

    body = f"""Hi {greeting_name},

Before {company} submits Q4 data on the MARS portal, we built a pre-submission audit engine specifically for Oman Oil & Gas contractors working with PDO, OQ, and OXY.

Most contractors lose 3% to 8% in operator invoice withholdings due to two preventable issues:
1. Duplicate Omani Civil IDs billed across multiple contracts (causing instant MARS portal rejection).
2. Missing JSRS, Riyada SME, or Made-in-Oman certificates that downgrade local spend to 0% ICV credit.

You can test our live MARS Pre-Submission Compliance Engine right now (no login required) to see how it flags portal errors and simulates shifting spend to eliminate invoice holdbacks in OMR:
{LIVE_APP_URL}

If you would like, reply with "Audit" and I will run a free, confidential pre-submission check on one of your sample Q3/Q4 spreadsheets so you can see the exact OMR risk before filing.

Best regards,
{SENDER_NAME}
ICV & MARS Compliance Desk
"""
    msg.set_content(body)
    return msg


def main():
    gmail_user = os.environ.get("GMAIL_USER", "").strip()
    gmail_pass = os.environ.get("GMAIL_APP_PASSWORD", "").strip()

    if not gmail_user or not gmail_pass:
        raise ValueError("Missing GMAIL_USER or GMAIL_APP_PASSWORD in GitHub Secrets!")

    if is_oman_weekend():
        print("Oman weekend (Friday/Saturday) — skipping today's outreach batch.")
        return

    if not os.path.exists(CSV_FILE):
        print(f"{CSV_FILE} not found.")
        return

    with open(CSV_FILE, mode="r", encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f))

    if not rows:
        print("No leads in CSV yet.")
        return

    sent_today = 0
    oman_time_str = (datetime.now(timezone.utc) + timedelta(hours=4)).strftime("%Y-%m-%d %H:%M GST")

    with smtplib.SMTP_SSL("smtp.gmail.com", 465) as server:
        server.login(gmail_user, gmail_pass)

        for row in rows:
            if sent_today >= DAILY_LIMIT:
                break
            if (row.get("Status") or "").strip() != "Pending":
                continue

            to_email = (row.get("Email") or "").strip()
            company = (row.get("Company_Name") or "your team").strip()
            contact = (row.get("Contact_Name") or "ICV & Procurement Team").strip()

            if not to_email:
                continue

            try:
                msg = build_email(to_email, company, contact, gmail_user)
                server.send_message(msg)
                row["Status"] = "Sent"
                row["Sent_At"] = oman_time_str
                sent_today += 1
                print(f"[{sent_today}/{DAILY_LIMIT}] Sent to {company} ({to_email})")
                time.sleep(random.randint(15, 25))  # Natural human delay
            except Exception as e:
                row["Status"] = f"Error: {str(e)[:40]}"
                print(f"Failed for {to_email}: {e}")

    fieldnames = ["Company_Name", "Contact_Name", "Email", "Website", "Status", "Sent_At"]
    with open(CSV_FILE, mode="w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)

    print(f"Batch complete. Total emails sent today: {sent_today}")


if __name__ == "__main__":
    main()