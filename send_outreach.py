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
MIN_DAILY_EMAILS = 5
MAX_DAILY_EMAILS = 7
GAP_SECONDS_MIN = 175  # ~3 minutes (2 min 55 sec)
GAP_SECONDS_MAX = 195  # ~3 minutes (3 min 15 sec)


def get_oman_now() -> datetime:
    # Oman Standard Time = UTC + 4
    return datetime.now(timezone.utc) + timedelta(hours=4)


def is_oman_weekend(oman_now: datetime) -> bool:
    # Oman working week: Sunday (6) to Thursday (3) | Weekend: Friday (4), Saturday (5)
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


def save_csv(rows: list[dict]):
    fieldnames = ["Company_Name", "Contact_Name", "Email", "Website", "Status", "Sent_At"]
    with open(CSV_FILE, mode="w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def main():
    gmail_user = os.environ.get("GMAIL_USER", "").strip()
    gmail_pass = os.environ.get("GMAIL_APP_PASSWORD", "").strip()

    if not gmail_user or not gmail_pass:
        raise ValueError("Missing GMAIL_USER or GMAIL_APP_PASSWORD in GitHub Secrets!")

    oman_now = get_oman_now()
    if is_oman_weekend(oman_now):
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

    # Safety Check: Count emails already sent today so re-running never exceeds 5-7/day
    today_date = oman_now.strftime("%Y-%m-%d")
    already_sent_today = sum(
        1 for r in rows
        if (r.get("Status") or "").strip() == "Sent"
        and (r.get("Sent_At") or "").strip().startswith(today_date)
    )

    daily_limit = random.randint(MIN_DAILY_EMAILS, MAX_DAILY_EMAILS)
    remaining_quota = max(0, daily_limit - already_sent_today)

    if remaining_quota == 0:
        print(f"Daily cap already reached ({already_sent_today} emails sent today on {today_date}). Stopping.")
        return

    pending_rows = [r for r in rows if (r.get("Status") or "").strip() == "Pending" and (r.get("Email") or "").strip()]
    batch = pending_rows[:remaining_quota]

    if not batch:
        print("No Pending leads left in oman_contractors.csv.")
        return

    sent_now = 0
    with smtplib.SMTP_SSL("smtp.gmail.com", 465) as server:
        server.login(gmail_user, gmail_pass)

        for idx, row in enumerate(batch):
            to_email = row["Email"].strip()
            company = (row.get("Company_Name") or "your team").strip()
            contact = (row.get("Contact_Name") or "ICV & Procurement Team").strip()

            try:
                msg = build_email(to_email, company, contact, gmail_user)
                server.send_message(msg)
                row["Status"] = "Sent"
                row["Sent_At"] = get_oman_now().strftime("%Y-%m-%d %H:%M GST")
                sent_now += 1
                save_csv(rows)
                print(f"[{sent_now}/{len(batch)}] Sent to {company} ({to_email}) at {row['Sent_At']}")

                # Wait ~3 minutes before next email (skip wait after the final email)
                if idx < len(batch) - 1:
                    wait_sec = random.randint(GAP_SECONDS_MIN, GAP_SECONDS_MAX)
                    print(f"Waiting {wait_sec} seconds (~3 mins) before next email...")
                    time.sleep(wait_sec)

            except Exception as e:
                row["Status"] = f"Error: {str(e)[:40]}"
                save_csv(rows)
                print(f"Failed for {to_email}: {e}")

    print(f"Batch complete. Sent {sent_now} emails today (Total today: {already_sent_today + sent_now}).")


if __name__ == "__main__":
    main()
