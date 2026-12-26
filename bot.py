import json, os, sys
import requests
from bs4 import BeautifulSoup

# ===== YOUR SETTINGS =====
PAGES = {
    "CEnT-S": "https://testcisia.it/calendario.php?tolc=cents&l=gb&lingua=inglese",
    "TOLC-I": "https://testcisia.it/calendario.php?tolc=ingegneria&l=gb",
    "TOLC-E": "https://testcisia.it/calendario.php?tolc=economia&l=gb",
}
FORMATS = ["CENT@HOME", "TOLC@CASA"]   # [] = all formats, including test centres
# =========================

TOKEN = os.environ["TELEGRAM_TOKEN"]
CHAT_ID = os.environ["TELEGRAM_CHAT_ID"]
STATE_FILE = "state.json"

def send(text):
    r = requests.post(f"https://api.telegram.org/bot{TOKEN}/sendMessage",
                      data={"chat_id": CHAT_ID, "text": text}, timeout=30)
    r.raise_for_status()

def parse(html):
    rows = []
    for tr in BeautifulSoup(html, "html.parser").find_all("tr"):
        c = [td.get_text(" ", strip=True) for td in tr.find_all("td")]
        if len(c) >= 8:
            fmt, uni, region, city, deadline, seats, status, date = c[:8]
            rows.append(dict(fmt=fmt, uni=uni, city=city, deadline=deadline,
                             seats=seats, status=status.upper(), date=date))
    return rows

def main():
    try:
        with open(STATE_FILE) as f:
            old = set(json.load(f))
    except FileNotFoundError:
        old = set()

    new, failed = set(), False
    for test, url in PAGES.items():
        try:
            r = requests.get(url, timeout=30, headers={"User-Agent": "Mozilla/5.0"})
            r.raise_for_status()
            rows = parse(r.text)
            if not rows:
                raise ValueError("no table rows found")
        except Exception as e:
            print(f"{test}: check failed: {e}")
            failed = True
            new |= {k for k in old if k.startswith(test + "|")}
            continue
        print(f"{test}: {len(rows)} sessions read")
        for s in rows:
            if s["status"] != "AVAILABLE SEATS":
                continue
            if FORMATS and s["fmt"].upper() not in FORMATS:
                continue
            key = "|".join([test, s["fmt"], s["uni"], s["date"]])
            if key not in old:
                send(f"🔔 {test} seats available!\n{s['date']} - {s['fmt']}\n"
                     f"{s['uni']} ({s['city']})\nSeats: {s['seats']}\n"
                     f"Book before: {s['deadline']}\n{url}")
            new.add(key)

    with open(STATE_FILE, "w") as f:
        json.dump(sorted(new), f)
    if failed:
        sys.exit(1)

if __name__ == "__main__":
    main()
