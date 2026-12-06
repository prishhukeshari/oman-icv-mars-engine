import csv
import html
import os
import re
import threading
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from urllib.parse import quote_plus, urljoin, urlparse

import requests
import urllib3
from bs4 import BeautifulSoup

urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

CSV_FILE = "oman_contractors.csv"
TARGET_LEADS = 230

# 115+ Tier-1 & Tier-2 Omani Oil & Gas, EPC, Drilling, Logistics & Industrial Contractors
TARGET_CONTRACTORS = [
    ("Galfar Engineering & Contracting", "https://www.galfar.com"),
    ("Al Turki Enterprises", "https://www.alturki.com"),
    ("Special Technical Services (STS)", "https://www.stsoman.com"),
    ("Arabian Industries", "https://www.arabian-industries.net"),
    ("Douglas OHI", "https://www.douglasohi.com"),
    ("Bahwan Engineering Company", "https://www.bahwanengineering.com"),
    ("Abraj Energy Services", "https://www.abrajenergy.com"),
    ("Al Shawamikh Oil Services", "https://www.alshawamikh.com"),
    ("MB Petroleum Services", "https://www.mbpetroleum.com"),
    ("Dalma Energy", "https://www.dalmaenergy.com"),
    ("Oman Oilfields Supply Center", "https://www.oosc.com.om"),
    ("Technical Trading Company", "https://www.ttc-oman.com"),
    ("Gulf Petrochemical Services (GPS)", "https://www.gpsoman.com"),
    ("Desert Line Projects", "https://www.desertline.com"),
    ("Ray International", "https://www.rayoman.com"),
    ("Target LLC", "https://www.targetllc.com"),
    ("Al Hassan Engineering", "https://www.al-hassan.com"),
    ("Oman Shapoorji Company", "https://www.shapoorjipallonji.com"),
    ("Special Oilfield Services", "https://www.sosoman.com"),
    ("Al Baraka Oilfield Services", "https://www.albarakaoil.com"),
    ("TruckOman Oil & Gas", "https://www.truckoman.com"),
    ("Muscat Gases Company", "https://www.muscatgases.com"),
    ("Oman Cables Industry", "https://www.omancables.com"),
    ("Sohar International Urea & Chemical", "https://www.siuci.com"),
    ("Majan Consolidated", "https://www.majan.com.om"),
    ("Zubair Oil & Gas", "https://www.zubaircorp.com"),
    ("Towell Engineering", "https://www.towellengineering.com"),
    ("Khalid Bin Ahmed & Sons", "https://www.kbas.com.om"),
    ("Oman National Engineering (ONEIC)", "https://www.oneic.com.om"),
    ("Al Tasnim Enterprises", "https://www.altasnim.com"),
    ("Sarooj Construction Company", "https://www.sarooj.com"),
    ("Federated Transformers & Controls", "https://www.ftcoman.com"),
    ("Voltamp Energy SAOG", "https://www.voltampoman.com"),
    ("Jindal Shadeed Iron & Steel", "https://www.jindalshadeed.com"),
    ("Oman Drydock Company", "https://www.omandrydock.com"),
    ("Salalah Methanol Company", "https://www.smc.co.om"),
    ("Oman Methanol Company", "https://www.omanmethanol.com"),
    ("Oman Flour Mills / Logistics", "https://www.omanflourmills.com"),
    ("Al Sulaimi Group", "https://www.alsulaimi.com"),
    ("Mohsin Haider Darwish (MHD)", "https://www.mhdoman.com"),
    ("Suhail Bahwan Group", "https://www.suhailbahwangroup.com"),
    ("Shanfari Group of Companies", "https://www.shanfari.com"),
    ("Oman Holdings International (OHI)", "https://www.ohigroup.com"),
    ("Assarain Group of Companies", "https://www.assarain.com"),
    ("Al Ansari Trading Enterprise", "https://www.alansarioman.com"),
    ("Muscat Overseas Group", "https://www.muscatoverseas.com"),
    ("WJ Towell & Co", "https://www.wjtowell.com"),
    ("Khimji Ramdas Infrastructure", "https://www.khimji.com"),
    ("Zawawi Trading Company", "https://www.zawawitrading.com"),
    ("Oman Trading Establishment (OTE)", "https://www.otegroup.com"),
    ("Al Naba Services", "https://www.alnaba.com"),
    ("Renaissance Services SAOG", "https://www.renaissanceoman.com"),
    ("National Detergent Company", "https://www.ndcoman.com"),
    ("Oman Cement Company", "https://www.omancement.com"),
    ("Raysut Cement Company", "https://www.raysutcement.com.om"),
    ("Al Jazeera Steel Products", "https://www.jazeerasteel.com"),
    ("Oman Fiber Optic", "https://www.omanfiber.com"),
    ("Areej Vegetable Oils", "https://www.areej.com"),
    ("Majan Electricity / Infra", "https://www.majanco.co.om"),
    ("Oman Oil Marketing Company", "https://www.oomco.com"),
    ("Al Maha Petroleum Products", "https://www.almaha.com.om"),
    ("Shell Oman Marketing", "https://www.shelloman.com.om"),
    ("OQGN / Oman Gas", "https://www.oqgn.om"),
    ("NAMA Group Oman", "https://www.namagroup.om"),
    ("Haya Water / Nama Water", "https://www.haya.com.om"),
    ("Oman Aviation Services", "https://www.omanairports.co.om"),
    ("Asyad Group Oman", "https://www.asyad.om"),
    ("Sohar Port and Freezone", "https://www.soharportandfreezone.com"),
    ("Port of Duqm Company", "https://www.portduqm.com"),
    ("Salalah Port Services", "https://www.salalahport.com"),
    ("Oman Logistics Company", "https://www.omanlogistics.om"),
    ("Bahwan CyberTek Oman", "https://www.bahwancybertek.com"),
    ("Oman Data Park", "https://www.omandatapark.com"),
    ("National Gas Company SAOG", "https://www.nationalgas.co.om"),
    ("A'Saffa Foods / Industrial", "https://www.asaffa.com"),
    ("Oman Chlorine SAOG", "https://www.omanchlorine.com"),
    ("Oman Chromite Company", "https://www.omanchromite.com"),
    ("Minerals Development Oman", "https://www.mdo.om"),
    ("Takamul Investment Company", "https://www.takamul.com"),
    ("Oman Investment & Finance (OIFC)", "https://www.oifcoman.com"),
    ("Al Anwar Holdings", "https://www.alanwar.com"),
    ("Oman United Engineering Services", "https://www.ouesoman.com"),
    ("Technical Supplies International", "https://www.tsioman.com"),
    ("Gulf Engineering & Consultancy", "https://www.gecoman.com"),
    ("Middle East Engineering Oman", "https://www.meeoman.com"),
    ("Al Fairuz Trading & Contracting", "https://www.alfairuz.com"),
    ("Nizwa Engineering & Construction", "https://www.nizwaeng.com"),
    ("Duqm Engineering & Logistics", "https://www.duqmeng.com"),
    ("Sohar Industrial Supplies", "https://www.soharindustrial.com"),
    ("Muscat Engineering & Contracting", "https://www.muscateng.com"),
    ("Oman Mechanical Services", "https://www.omsoman.com"),
    ("Gulf Energy Oman", "https://www.gulfenergy.om"),
    ("PetroGas E&P Oman", "https://www.petrogas.com.om"),
    ("CC Energy Development Oman", "https://www.cced.com.om"),
    ("Daleel Petroleum", "https://www.daleelpetroleum.com"),
    ("Ara Petroleum Oman", "https://www.arapetroleum.com"),
    ("Tethys Oil Oman", "https://www.tethysoil.com"),
    ("Medco Energi Oman", "https://www.medcoenergi.com"),
    ("Eni Oman", "https://www.eni.com"),
    ("TotalEnergies Oman", "https://www.totalenergies.om"),
    ("BP Oman", "https://www.bp.com"),
    ("Occidental Oman (OXY)", "https://www.oxy.com"),
    ("Petroleum Development Oman (PDO)", "https://www.pdo.co.om"),
    ("Oman LNG", "https://www.omanlng.co.om"),
    ("OQ Exploration & Production", "https://www.oq.com"),
    ("Bauer Nimr LLC", "https://www.bauernimr.com"),
    ("Veolia Water Technologies Oman", "https://www.veoliawatertechnologies.com"),
    ("Suez Water Oman", "https://www.suez.com"),
    ("Worley Oman", "https://www.worley.com"),
    ("Wood Group Oman", "https://www.woodplc.com"),
    ("Kent Plc Oman", "https://www.kentplc.com"),
    ("Petrofac Oman", "https://www.petrofac.com"),
    ("Mott MacDonald Oman", "https://www.mottmac.com"),
    ("AtkinsRealis Oman", "https://www.atkinsrealis.com"),
    ("Parsons Oman", "https://www.parsons.com"),
]

SEARCH_QUERIES = [
    '"oil and gas" contractor Oman email',
    '"oilfield" services Muscat Oman email',
    '"PDO" approved contractor Oman email',
    '"OQ" vendor contractor Oman email',
    '"JSRS" certified company Oman email',
    '"ICV" Oman oil gas contractor email',
    'EPC contractor Muscat Oman "info@" OR "tenders@"',
    'mechanical contractor Sohar Oman email',
    'electrical instrumentation contractor Oman email',
    'pipeline welding fabrication Oman email',
    'valve pipes fittings supplier Muscat Oman email',
    'drilling well services Oman email',
    'heavy transport logistics contractor Oman email',
    'scaffolding insulation painting contractor Oman email',
    'NDT inspection calibration services Oman email',
    'civil construction contractor Nizwa Duqm Oman email',
    'HVAC MEP contractor Muscat Oman email',
    'safety HSE equipment supplier Oman email',
    'industrial maintenance contractor Sohar Salalah Oman email',
    'Rusayl industrial estate engineering company Oman email',
    'Sohar freezone industrial company email',
    'Duqm SEZ contractor engineering email',
    'crane rental heavy equipment Oman email',
    'water treatment chemical supplier Oman email',
    'steel fabrication workshop Muscat Oman email',
]

BAD_DOMAINS = {
    "example.com", "domain.com", "email.com", "sentry.io", "wixpress.com",
    "google.com", "facebook.com", "linkedin.com", "twitter.com", "instagram.com",
    "youtube.com", "w3.org", "schema.org", "wordpress.org", "duckduckgo.com",
    "bing.com", "microsoft.com", "yahoo.com", "apple.com", "cloudflare.com",
    "amazonaws.com", "github.com", "wikipedia.org",
}

BAD_PREFIXES = (
    "noreply", "no-reply", "donotreply", "do-not-reply", "privacy",
    "webmaster", "postmaster", "abuse", "mailer-daemon", "unsubscribe",
    "support@wix", "support@wordpress",
)

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "en-US,en;q=0.9",
}

lock = threading.Lock()


def load_existing_leads():
    leads = []
    seen_emails = set()
    if os.path.exists(CSV_FILE):
        with open(CSV_FILE, mode="r", encoding="utf-8-sig", newline="") as f:
            reader = csv.DictReader(f)
            for row in reader:
                email = (row.get("Email") or "").strip().lower()
                if email:
                    seen_emails.add(email)
                    leads.append(row)
    return leads, seen_emails


def save_leads(leads):
    fieldnames = ["Company_Name", "Contact_Name", "Email", "Website", "Status", "Sent_At"]
    with open(CSV_FILE, mode="w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(leads)


def extract_valid_emails(raw_html: str) -> set[str]:
    text = html.unescape(raw_html or "")
    # Normalize common obfuscations
    text = re.sub(r"\s*\[at\]\s*|\s*\(at\)\s*", "@", text, flags=re.IGNORECASE)
    text = re.sub(r"\s*\[dot\]\s*|\s*\(dot\)\s*", ".", text, flags=re.IGNORECASE)

    raw_emails = re.findall(r"[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}", text)
    valid = set()
    for em in raw_emails:
        em_low = em.lower().strip(".,;:()[]<>\"'")
        if len(em_low) > 75 or len(em_low) < 6:
            continue
        if any(em_low.endswith(ext) for ext in (".png", ".jpg", ".jpeg", ".gif", ".svg", ".webp", ".css", ".js", ".pdf", ".mp4")):
            continue
        domain = em_low.split("@")[-1]
        if "." not in domain or domain in BAD_DOMAINS or any(bad in domain for bad in BAD_DOMAINS):
            continue
        if em_low.startswith(BAD_PREFIXES):
            continue
        valid.add(em_low)
    return valid


def guess_contact_name(email: str) -> str:
    local = email.split("@")[0].lower()
    generic = {
        "info", "contact", "tenders", "tender", "procurement", "sales", "hr",
        "icv", "admin", "support", "enquiry", "enquiries", "projects", "oman",
        "muscat", "sohar", "duqm", "office", "mail", "commercial", "bd", "marketing",
        "contracts", "operations", "careers", "jobs", "reception", "general",
    }
    if local in generic or any(g in local for g in generic):
        return "ICV & Procurement Team"
    parts = re.split(r"[._-]", local)
    if parts and len(parts[0]) >= 3 and parts[0].isalpha():
        return parts[0].capitalize()
    return "ICV & Procurement Team"


def crawl_company_site(company_name: str, base_url: str) -> tuple[str, str, set[str]]:
    found = set()
    session = requests.Session()
    session.headers.update(HEADERS)

    pages_to_check = [base_url]
    # Also probe standard contact URLs directly
    parsed_root = f"{urlparse(base_url).scheme}://{urlparse(base_url).netloc}"
    for slug in ["/contact", "/contact-us", "/about-us", "/en/contact-us"]:
        candidate = parsed_root + slug
        if candidate not in pages_to_check:
            pages_to_check.append(candidate)

    try:
        resp = session.get(base_url, timeout=8, verify=False)
        found.update(extract_valid_emails(resp.text))
        soup = BeautifulSoup(resp.text, "html.parser")

        for a in soup.find_all("a", href=True):
            href = a["href"].strip()
            if href.lower().startswith("mailto:"):
                found.update(extract_valid_emails(href.replace("mailto:", "")))
            elif any(k in href.lower() for k in ["contact", "about", "reach", "tender", "icv", "jsrs", "procurement", "office", "branch", "vendor", "supplier"]):
                full_url = urljoin(base_url, href)
                if urlparse(full_url).netloc == urlparse(base_url).netloc and full_url not in pages_to_check:
                    pages_to_check.append(full_url)
    except Exception:
        pass

    for page_url in pages_to_check[1:8]:
        try:
            r = session.get(page_url, timeout=6, verify=False)
            if r.status_code == 200:
                found.update(extract_valid_emails(r.text))
        except Exception:
            continue

    return company_name, base_url, found


def add_discovered_emails(leads: list, seen_emails: set, company: str, website: str, emails: set[str]):
    added = 0
    with lock:
        for em in emails:
            if em not in seen_emails and len(leads) < TARGET_LEADS:
                seen_emails.add(em)
                leads.append({
                    "Company_Name": company[:65],
                    "Contact_Name": guess_contact_name(em),
                    "Email": em,
                    "Website": website[:90],
                    "Status": "Pending",
                    "Sent_At": "",
                })
                added += 1
    return added


def search_bing_sites(query: str) -> list[tuple[str, str, set[str]]]:
    discovered = []
    try:
        url = f"https://www.bing.com/search?q={quote_plus(query)}&count=30"
        resp = requests.get(url, headers=HEADERS, timeout=10, verify=False)
        soup = BeautifulSoup(resp.text, "html.parser")
        for li in soup.select("li.b_algo"):
            a_tag = li.select_one("h2 a")
            if not a_tag or not a_tag.get("href", "").startswith("http"):
                continue
            link = a_tag["href"]
            domain = urlparse(link).netloc.lower()
            if any(bad in domain for bad in BAD_DOMAINS):
                continue
            title = a_tag.get_text(" ", strip=True).split("-")[0].split("|")[0].strip() or domain
            snippet_emails = extract_valid_emails(li.get_text(" ", strip=True))
            root_url = f"{urlparse(link).scheme}://{urlparse(link).netloc}"
            discovered.append((title, root_url, snippet_emails))
    except Exception:
        pass
    return discovered


def main():
    leads, seen_emails = load_existing_leads()
    print(f"Starting with {len(leads)} existing verified leads...")

    # Phase 1: Parallel deep-crawl of 115+ Omani Oil & Gas & Industrial Contractors
    with ThreadPoolExecutor(max_workers=12) as executor:
        futures = [executor.submit(crawl_company_site, name, url) for name, url in TARGET_CONTRACTORS]
        for fut in as_completed(futures):
            if len(leads) >= TARGET_LEADS:
                break
            company_name, site_url, emails = fut.result()
            if emails:
                count = add_discovered_emails(leads, seen_emails, company_name, site_url, emails)
                if count:
                    print(f"  + [{len(leads)}/{TARGET_LEADS}] {company_name}: +{count} email(s)")

    # Phase 2: Multi-query Bing Discovery + Deep Crawl for remaining leads up to 230+
    if len(leads) < TARGET_LEADS:
        print(f"\nPhase 2: Discovering additional Oman contractors ({len(leads)}/{TARGET_LEADS} so far)...")
        crawled_domains = {urlparse(u).netloc.lower() for _, u in TARGET_CONTRACTORS}

        for query in SEARCH_QUERIES:
            if len(leads) >= TARGET_LEADS:
                break
            results = search_bing_sites(query)
            sites_to_crawl = []

            for title, root_url, snippet_emails in results:
                if snippet_emails:
                    add_discovered_emails(leads, seen_emails, title, root_url, snippet_emails)
                dom = urlparse(root_url).netloc.lower()
                if dom and dom not in crawled_domains:
                    crawled_domains.add(dom)
                    sites_to_crawl.append((title, root_url))

            if sites_to_crawl and len(leads) < TARGET_LEADS:
                with ThreadPoolExecutor(max_workers=10) as executor:
                    futures = [executor.submit(crawl_company_site, t, u) for t, u in sites_to_crawl]
                    for fut in as_completed(futures):
                        if len(leads) >= TARGET_LEADS:
                            break
                        c_name, s_url, ems = fut.result()
                        if ems:
                            count = add_discovered_emails(leads, seen_emails, c_name, s_url, ems)
                            if count:
                                print(f"  + [{len(leads)}/{TARGET_LEADS}] {c_name}: +{count} email(s)")
            time.sleep(1.5)

    save_leads(leads)
    print(f"\n✅ Done! Total verified contractor emails saved in {CSV_FILE}: {len(leads)}")


if __name__ == "__main__":
    main()