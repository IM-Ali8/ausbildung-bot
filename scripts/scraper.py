"""
Ausbildung Bot - Ali Moslehi
Scrapes ausbildung.de and azubi.de for IT and Kfz jobs
"""

import requests
from bs4 import BeautifulSoup
import json
import os
import time
import smtplib
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from datetime import datetime
import re

BEWERBER = {
    "vorname": "Ali",
    "nachname": "Moslehi",
    "email": "alimoslehi527@gmail.com",
    "telefon": "+90 356 958 7904",
    "adresse": "Istanbul, Türkei",
    "geburtsdatum": "28.05.2004",
    "geburtsort": "Teheran, Iran",
    "sprachen": "Deutsch (B2), Englisch (fließend), Persisch (Muttersprache)",
    "abschluss": "Abitur (Note: 16.04) – Mathematik und Physik",
}

SUCHBEGRIFFE = {
    "it": [
        "Fachinformatiker Systemintegration",
        "Fachinformatiker Anwendungsentwicklung",
        "IT-Systemelektroniker",
        "Cyber Security Ausbildung",
    ],
    "kfz": [
        "Kfz-Mechatroniker",
        "Kraftfahrzeugmechatroniker",
    ]
}

REGIONEN = [
    "Deutschland",
    "Bayern",
    "Baden-Württemberg",
    "Nordrhein-Westfalen",
    "Berlin",
    "Österreich",
]

# فقط آگهی‌هایی که این کلمات رو دارن قبول میشن
IT_KEYWORDS = [
    "fachinformatiker", "it-systemelektroniker", "cyber security",
    "netzwerktechniker", "systemintegration", "anwendungsentwicklung",
    "fachinformatik", "it-kaufmann", "informatikkaufmann"
]
KFZ_KEYWORDS = [
    "kfz-mechatroniker", "kfz mechatroniker", "kraftfahrzeugmechatroniker",
    "mechatroniker", "kfz-technik"
]

# این کلمات باعث رد شدن آگهی میشن — حتی اگه بالا match شده باشه
BLACKLIST = [
    "bankkaufmann", "einzelhandel", "verkäufer", "handelsfachwirt",
    "drogist", "hörakustiker", "fleisch", "bäcker", "friseur",
    "versicherung", "logistik", "kaufmann", "bürokaufmann",
    "industriekaufmann", "groß", "außenhandel", "spedition",
    "tourismus", "hotelfach", "koch", "gastronomie", "pflege",
    "medizin", "zahnarzt", "apotheke", "erzieher", "sozial"
]

def ist_relevant(titel):
    titel_lower = titel.lower()
    
    # اول چک کن blacklist نباشه
    for b in BLACKLIST:
        if b in titel_lower:
            return False
    
    # بعد چک کن keyword داشته باشه
    for k in IT_KEYWORDS + KFZ_KEYWORDS:
        if k in titel_lower:
            return True
    
    return False

def scrape_ausbildung_de(suchbegriff, region="Deutschland"):
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/120.0.0.0 Safari/537.36",
        "Accept-Language": "de-DE,de;q=0.9",
    }
    query = suchbegriff.replace(" ", "+")
    region_query = region.replace(" ", "+")
    url = f"https://www.ausbildung.de/suche/?q={query}&location={region_query}"
    stellenangebote = []
    try:
        resp = requests.get(url, headers=headers, timeout=15)
        soup = BeautifulSoup(resp.text, "html.parser")
        cards = soup.find_all("div", class_=re.compile(r"job-card|listing|result-item|search-result", re.I))
        if not cards:
            cards = soup.find_all("article")
        for card in cards[:10]:
            stelle = {}
            title_el = card.find(["h2", "h3", "a"], class_=re.compile(r"title|heading|job-title", re.I))
            if not title_el:
                title_el = card.find(["h2", "h3"])
            stelle["titel"] = title_el.get_text(strip=True) if title_el else ""
            if not stelle["titel"] or not ist_relevant(stelle["titel"]):
                continue
            company_el = card.find(class_=re.compile(r"company|employer|firma|unternehmen", re.I))
            stelle["firma"] = company_el.get_text(strip=True) if company_el else "Unbekannt"
            loc_el = card.find(class_=re.compile(r"location|ort|city|standort", re.I))
            stelle["ort"] = loc_el.get_text(strip=True) if loc_el else region
            link_el = card.find("a", href=True)
            if link_el:
                href = link_el["href"]
                stelle["link"] = href if href.startswith("http") else f"https://www.ausbildung.de{href}"
            else:
                stelle["link"] = url
            stelle["email"] = None
            stelle["quelle"] = "ausbildung.de"
            stelle["datum"] = datetime.now().strftime("%Y-%m-%d")
            stellenangebote.append(stelle)
    except Exception as e:
        print(f"⚠️ ausbildung.de Fehler ({suchbegriff}): {e}")
    return stellenangebote

def scrape_azubi_de(suchbegriff, region="Deutschland"):
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/120.0.0.0 Safari/537.36",
        "Accept-Language": "de-DE,de;q=0.9"
    }
    query = suchbegriff.replace(" ", "-").lower()
    url = f"https://www.azubi.de/ausbildungsplatz/{query}"
    stellenangebote = []
    try:
        resp = requests.get(url, headers=headers, timeout=15)
        soup = BeautifulSoup(resp.text, "html.parser")
        cards = soup.find_all("div", class_=re.compile(r"job|listing|card|offer|stelle", re.I))
        for card in cards[:10]:
            stelle = {}
            title_el = card.find(["h2", "h3", "h4"])
            stelle["titel"] = title_el.get_text(strip=True) if title_el else ""
            if not stelle["titel"] or not ist_relevant(stelle["titel"]):
                continue
            company_el = card.find(class_=re.compile(r"company|employer|firma", re.I))
            stelle["firma"] = company_el.get_text(strip=True) if company_el else "Unbekannt"
            loc_el = card.find(class_=re.compile(r"location|city|ort", re.I))
            stelle["ort"] = loc_el.get_text(strip=True) if loc_el else region
            link_el = card.find("a", href=True)
            if link_el:
                href = link_el["href"]
                stelle["link"] = href if href.startswith("http") else f"https://www.azubi.de{href}"
            else:
                stelle["link"] = url
            stelle["email"] = None
            stelle["quelle"] = "azubi.de"
            stelle["datum"] = datetime.now().strftime("%Y-%m-%d")
            stellenangebote.append(stelle)
    except Exception as e:
        print(f"⚠️ azubi.de Fehler ({suchbegriff}): {e}")
    return stellenangebote

def email_aus_seite_holen(url):
    headers = {"User-Agent": "Mozilla/5.0 Chrome/120.0.0.0"}
    try:
        resp = requests.get(url, headers=headers, timeout=10)
        soup = BeautifulSoup(resp.text, "html.parser")
        text = soup.get_text()
        emails = re.findall(r'[a-zA-Z0-9._%+\-]+@[a-zA-Z0-9.\-]+\.[a-zA-Z]{2,}', text)
        skip = ["noreply", "no-reply", "info@ausbildung", "info@azubi", "support@", "newsletter@"]
        for email in emails:
            if not any(s in email.lower() for s in skip):
                return email
    except:
        pass
    return None

def bewerbungsschreiben_erstellen(stelle):
    heute = datetime.now().strftime("%d.%B %Y").replace(
        "January","Januar").replace("February","Februar").replace(
        "March","März").replace("May","Mai").replace(
        "June","Juni").replace("July","Juli").replace(
        "October","Oktober").replace("December","Dezember")

    titel_lower = stelle["titel"].lower()
    if any(k in titel_lower for k in KFZ_KEYWORDS):
        kern = """Durch meine Erfahrung in der Reparatur von Industriemaschinen und elektronischen Geräten 
habe ich ein solides Verständnis für technische Systeme und Fehlerdiagnose entwickelt. 
Die Schnittstelle zwischen Mechanik und IT-Steuerung fasziniert mich besonders."""
        motiv = f"""Die Ausbildung zum/zur {stelle['titel']} bei {stelle['firma']} begeistert mich, 
weil moderne Fahrzeugtechnik zunehmend von Elektronik und Software geprägt wird."""
    else:
        kern = """Mit meinen Zertifizierungen in Microsoft Azure (AZ-104), ISO/IEC 27001 Informationssicherheit 
und mehrjähriger Erfahrung in IT-Support, Netzwerksicherheit und Hardware-Reparatur bringe ich 
fundiertes technisches Wissen mit. Meine Kenntnisse in Cloud-Administration und IT-Security 
entsprechen modernen Unternehmensanforderungen."""
        motiv = f"""Die Ausbildung zum/zur {stelle['titel']} bei {stelle['firma']} entspricht genau 
meinen beruflichen Zielen. Ich möchte meine praktischen IT-Kenntnisse in einem professionellen 
deutschen Unternehmen vertiefen und weiterentwickeln."""

    return f"""{BEWERBER['vorname']} {BEWERBER['nachname']}
{BEWERBER['adresse']}
E-Mail: {BEWERBER['email']}
Tel.: {BEWERBER['telefon']}

Istanbul, den {heute}

{stelle['firma']}
{stelle['ort']}

Bewerbung um einen Ausbildungsplatz als {stelle['titel']}

Sehr geehrte Damen und Herren,

mit großem Interesse habe ich Ihre Ausbildungsstelle als {stelle['titel']} entdeckt und bewerbe 
mich hiermit um diese Position.

{motiv}

{kern}

Zu meiner Person: Ich bin {BEWERBER['vorname']} {BEWERBER['nachname']}, geboren am {BEWERBER['geburtsdatum']} 
in {BEWERBER['geburtsort']}. Ich habe mein Abitur im Fachbereich Mathematik und Physik mit einer 
Gesamtnote von 16,04 erfolgreich abgeschlossen.

Meine Deutschkenntnisse auf B2-Niveau (TELC-Zertifikat, Januar 2025) ermöglichen mir eine 
reibungslose Kommunikation in einem deutschen Arbeitsumfeld. Ich befinde mich derzeit in der 
Vorbereitung auf das C1-Niveau.

Ich würde mich sehr freuen, Sie in einem persönlichen Gespräch von meiner Motivation zu 
überzeugen.

Mit freundlichen Grüßen

{BEWERBER['vorname']} {BEWERBER['nachname']}

Anlagen: Lebenslauf, TELC B2 Zertifikat, Arbeitszeugnisse, Fachzertifikate
"""

def bereits_beworben_laden():
    pfad = os.path.join(os.path.dirname(__file__), "..", "data", "beworben.json")
    if os.path.exists(pfad):
        with open(pfad, "r", encoding="utf-8") as f:
            return json.load(f)
    return []

def bereits_beworben_speichern(liste):
    pfad = os.path.join(os.path.dirname(__file__), "..", "data", "beworben.json")
    os.makedirs(os.path.dirname(pfad), exist_ok=True)
    with open(pfad, "w", encoding="utf-8") as f:
        json.dump(liste, f, ensure_ascii=False, indent=2)

def bewerbung_per_email_senden(stelle, brief, smtp_config):
    if not stelle.get("email"):
        return False
    try:
        msg = MIMEMultipart()
        msg["From"] = BEWERBER["email"]
        msg["To"] = stelle["email"]
        msg["Subject"] = f"Bewerbung – {stelle['titel']} – Ali Moslehi"
        msg.attach(MIMEText(brief, "plain", "utf-8"))
        server = smtplib.SMTP_SSL(smtp_config["host"], smtp_config["port"])
        server.login(smtp_config["user"], smtp_config["password"])
        server.sendmail(BEWERBER["email"], stelle["email"], msg.as_string())
        server.quit()
        print(f"✅ Gesendet: {stelle['firma']} ({stelle['email']})")
        return True
    except Exception as e:
        print(f"❌ Fehler: {e}")
        return False

def tages_report_senden(gesendete, bereit, smtp_config):
    if not gesendete and not bereit:
        print("Keine neuen Stellen heute.")
        return
    html = f"""<html><body style="font-family:Arial,sans-serif;max-width:800px;margin:0 auto;">
<h2 style="color:#1a5276;">🤖 AzubiBot – {datetime.now().strftime('%d.%m.%Y')}</h2>
<div style="background:#eafaf1;padding:15px;border-radius:8px;">
<b>✅ Automatisch gesendet:</b> {len(gesendete)}<br>
<b>🖱️ Bereit zum Submit:</b> {len(bereit)}
</div>"""
    if bereit:
        html += "<h3>🖱️ NUR 1 KLICK – Link öffnen + Submit!</h3>"
        for i, s in enumerate(bereit, 1):
            html += f"""<div style="border:1px solid #ccc;padding:15px;margin:10px 0;border-radius:8px;">
<h4>#{i} – {s['firma']} | {s['titel']} | {s['ort']}</h4>
<a href="{s['link']}" style="background:#e74c3c;color:white;padding:8px 16px;text-decoration:none;border-radius:4px;font-weight:bold;">🚀 JETZT BEWERBEN</a>
<pre style="background:#f8f9fa;padding:15px;margin-top:10px;white-space:pre-wrap;font-size:12px;">{s.get('bewerbungsschreiben','')}</pre>
</div>"""
    if gesendete:
        html += "<h3>✅ Automatisch per Email gesendet</h3><ul>"
        for s in gesendete:
            html += f"<li>{s['firma']} – {s['titel']} – {s['ort']} ({s.get('email','')})</li>"
        html += "</ul>"
    html += "</body></html>"
    try:
        msg = MIMEMultipart("alternative")
        msg["From"] = smtp_config["user"]
        msg["To"] = BEWERBER["email"]
        msg["Subject"] = f"🤖 AzubiBot – {len(bereit)} neue IT/Kfz Stellen ({datetime.now().strftime('%d.%m')})"
        msg.attach(MIMEText(html, "html", "utf-8"))
        server = smtplib.SMTP_SSL(smtp_config["host"], smtp_config["port"])
        server.login(smtp_config["user"], smtp_config["password"])
        server.sendmail(smtp_config["user"], BEWERBER["email"], msg.as_string())
        server.quit()
        print(f"✅ Report gesendet")
    except Exception as e:
        print(f"❌ Report-Fehler: {e}")

def main():
    print(f"\n{'='*60}")
    print(f"🤖 AZUBIBOT gestartet – {datetime.now().strftime('%d.%m.%Y %H:%M')}")
    print(f"{'='*60}\n")
    smtp_config = {
        "host": os.environ.get("SMTP_HOST", "smtp.gmail.com"),
        "port": int(os.environ.get("SMTP_PORT", "465")),
        "user": os.environ.get("SMTP_USER", ""),
        "password": os.environ.get("SMTP_PASSWORD", "")
    }
    bereits_beworben = bereits_beworben_laden()
    bereits_links = {s.get("link") for s in bereits_beworben}
    alle_stellen = []
    for kategorie, begriffe in SUCHBEGRIFFE.items():
        print(f"🔍 Suche {kategorie.upper()}...")
        for begriff in begriffe:
            for region in REGIONEN:
                alle_stellen.extend(scrape_ausbildung_de(begriff, region))
                time.sleep(2)
                alle_stellen.extend(scrape_azubi_de(begriff, region))
                time.sleep(2)
    print(f"\n📋 Gefunden (nur IT/Kfz): {len(alle_stellen)}")
    neue_stellen = []
    gesehen = set()
    for stelle in alle_stellen:
        key = f"{stelle['firma']}_{stelle['titel']}_{stelle['ort']}"
        if stelle["link"] not in bereits_links and key not in gesehen:
            gesehen.add(key)
            neue_stellen.append(stelle)
    print(f"🆕 Neu: {len(neue_stellen)}")
    gesendete = []
    bereit = []
    for stelle in neue_stellen:
        brief = bewerbungsschreiben_erstellen(stelle)
        stelle["bewerbungsschreiben"] = brief
        print(f"🔍 {stelle['firma']}...")
        stelle["email"] = email_aus_seite_holen(stelle["link"])
        time.sleep(1)
        bereits_beworben.append(stelle)
        if stelle["email"] and smtp_config["user"]:
            if bewerbung_per_email_senden(stelle, brief, smtp_config):
                gesendete.append(stelle)
        else:
            bereit.append(stelle)
    bereits_beworben_speichern(bereits_beworben)
    if smtp_config["user"]:
        tages_report_senden(gesendete, bereit, smtp_config)
    print(f"\n✅ {len(gesendete)} gesendet, {len(bereit)} bereit")

if __name__ == "__main__":
    main()
