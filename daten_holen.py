python
import re, csv, time, requests
from bs4 import BeautifulSoup

BASE = "https://www.verstummte-stimmen.de/biografien/"
text = open("namen.txt", encoding="utf-8").read()
paare = re.findall(r"\[([^\]]+)\]\(https?://[^)\s]*/biografien/([a-z0-9-]+)\)", text)

zeilen = []
for name, slug in paare:
    name = name.replace("\\", "")
    url = BASE + slug
    geboren = gestorben = beruf = ""
    status = "ok"
    try:
        r = requests.get(url, timeout=30, headers={"User-Agent": "Gedenkbot/1.0"})
        if r.status_code != 200:
            status = f"HTTP {r.status_code}"
        else:
            t = BeautifulSoup(r.text, "html.parser").get_text("\n")
            zl = [z.strip() for z in t.splitlines() if z.strip()]
            for i, z in enumerate(zl):
                if z.startswith("GEBOREN:"):
                    geboren = z.split(":", 1)[1].strip()
                    if i > 0:
                        beruf = zl[i - 1]
                if z.startswith("GESTORBEN:"):
                    gestorben = z.split(":", 1)[1].strip()
            if not geboren and not gestorben:
                status = "keine Daten"
    except Exception as e:
        status = "Fehler"
    zeilen.append([name, url, beruf, geboren, gestorben, status])
    time.sleep(1)

with open("daten.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow(["name", "url", "beruf", "geboren", "gestorben", "status"])
    w.writerows(zeilen)
print(len(zeilen), "Personen verarbeitet")
