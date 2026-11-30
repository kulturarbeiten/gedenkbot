import re, csv, time, unicodedata, requests
from bs4 import BeautifulSoup

BASE = "https://www.verstummte-stimmen.de/biografien/"
text = open("namen.txt", encoding="utf-8").read()


def slug_aus_name(name):
    name = re.sub(r"\(.*?\)", "", name)
    name = name.replace("ß", "ss").replace("ł", "l").replace("Ł", "L")
    name = unicodedata.normalize("NFKD", name)
    name = "".join(c for c in name if not unicodedata.combining(c))
    name = re.sub(r"[^a-zA-Z0-9]+", "-", name.lower()).strip("-")
    return name


paare = []
for name, slug in re.findall(r"\[([^\]]+)\]\(https?://[^)\s]*/biografien/([a-z0-9-]+)\)", text):
    paare.append((name.replace("\\", ""), slug))

if not paare:
    for zeile in text.splitlines():
        z = zeile.strip()
        if len(z) > 1:
            paare.append((z, slug_aus_name(z)))

print("Eintraege gefunden:", len(paare))
if not paare:
    raise SystemExit("namen.txt ist leer oder nicht lesbar")

zeilen = []
for name, slug in paare:
    url = BASE + slug
    geboren = gestorben = beruf = ""
    status = "ok"
    try:
        r = requests.get(url, timeout=30, headers={"User-Agent": "Gedenkbot/1.0"})
        if r.status_code != 200:
            status = "HTTP " + str(r.status_code)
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
    except Exception:
        status = "Fehler"
    zeilen.append([name, url, beruf, geboren, gestorben, status])
    time.sleep(1)

with open("daten.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow(["name", "url", "beruf", "geboren", "gestorben", "status"])
    w.writerows(zeilen)
print(len(zeilen), "Personen verarbeitet")
