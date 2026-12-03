import re, csv, time, unicodedata, requests
from bs4 import BeautifulSoup

BASE = "https://www.verstummte-stimmen.de/biografien/"
AUSNAHMEN = {"Therese Rothauser": "therese-rothauer"}
text = open("namen.txt", encoding="utf-8").read()

HAEUSER = {
    "@staatsoperberlin": (
        r"staatsoper unter den linden|unter den linden|preußische staatsoper|berliner staatsoper|staatsoper berlin|staatsoper, berlin|krolloper|hofoper in berlin|königliche hofoper berlin|berliner hofoper|königlichen oper in berlin",
        "berlin"),
    "@staatsoperhamburg": (
        r"hamburgische staatsoper|hamburgischen staatsoper|staatsoper hamburg|hamburger staatsoper|stadttheater hamburg|stadttheater in hamburg|hamburger stadttheater|hamburger oper",
        "hamburg"),
    "@semperoper": (
        r"semperoper|sächsische staatsoper|sächsischen staatsoper|staatsoper dresden|dresdner staatsoper|sächsische staatskapelle|staatskapelle dresden|dresdner oper|dresdner hofoper|hofoper dresden|hofoper in dresden|staatstheater dresden|dresdner staatstheater",
        "dresden"),
    "@staatsschauspieldresden": (
        r"staatsschauspiel(?!er)|dresdner schauspielhaus|schauspielhaus dresden|schauspielhaus in dresden|staatstheater dresden|dresdner staatstheater",
        None),
    "@diestaatstheaterstuttgart": (
        r"staatstheater stuttgart|stuttgarter staatstheater|württembergische staatstheater|württembergischen staatstheater|landestheater stuttgart|stuttgarter landestheater|landestheater in stuttgart|staatsoper stuttgart|stuttgarter oper|oper in stuttgart|stuttgarter hoftheater|hoftheater stuttgart|hoftheater in stuttgart|stuttgarter ballett",
        "stuttgart"),
}
STAEDTE = ["berlin", "hamburg", "dresden", "stuttgart"]
# Bayreuther Festspiele (@wagnerfestival): sicher, wenn Bayreuth als biografische Station
# (nicht Geburts- oder Sterbeort) aufgeführt ist; Erwähnungen nur im Text kommen zur Prüfung.
BAYREUTH = r"bayreuth|festspielhaus|grünen hügel"
# Von Hand geprüft: Festspielauftritte ohne eigene Station Bayreuth
BAYREUTH_JA = {"ottilie-metzger-lattermann", "kurt-prerauer"}  # Prerauer: Einsatz verhindert, Sonderfall


def ausschnitt(t, m):
    return t[max(0, m.start() - 50): m.end() + 50].replace("\n", " ")


def finde(body, stationen):
    sicher, pruefen, stellen = [], [], []
    for handle, (stark, schwach) in HAEUSER.items():
        m = re.search(stark, body, re.I)
        if m:
            sicher.append(handle)
            stellen.append(handle + ": " + ausschnitt(body, m))
    gefunden = " ".join(sicher).lower()
    for stadt in STAEDTE:
        haus_da = {"berlin": "staatsoperberlin", "hamburg": "staatsoperhamburg",
                   "dresden": "semperoper", "stuttgart": "staatstheaterstuttgart"}[stadt]
        if haus_da in gefunden:
            continue
        if stadt == "dresden" and "staatsschauspieldresden" in gefunden:
            continue
        in_station = any(stadt in s.lower() for s in stationen)
        m = re.search(stadt, body, re.I)
        if in_station or m:
            pruefen.append(stadt.capitalize() + (" (Station)" if in_station else ""))
            if m:
                stellen.append(stadt + "?: " + ausschnitt(body, m))
    return sicher, pruefen, stellen


def bayreuth(body, stationen):
    station = any(re.match(r"^\d{4}\s+bayreuth\b", s, re.I) for s in stationen[1:])
    m = re.search(BAYREUTH, body, re.I)
    if station:
        return "sicher", ("@wagnerfestival: " + ausschnitt(body, m)) if m else "@wagnerfestival: Station Bayreuth"
    if m:
        return "pruefen", "bayreuth?: " + ausschnitt(body, m)
    return "", ""


def slug_aus_name(name):
    name = re.sub(r"\(.*?\)", "", name)
    name = name.replace("ß", "ss").replace("ł", "l").replace("Ł", "L")
    name = unicodedata.normalize("NFKD", name)
    name = "".join(c for c in name if not unicodedata.combining(c))
    return re.sub(r"[^a-zA-Z0-9]+", "-", name.lower()).strip("-")


def stelle(zl, marker):
    for i, z in enumerate(zl):
        if z.strip("* ").lower() == marker and i + 1 < len(zl):
            m = re.match(r"^(\d{4})\s+(.+)$", zl[i + 1])
            if m:
                return m.group(2).strip()
    return ""


def schneide(zl):
    for i, z in enumerate(zl):
        if z.startswith("BIOGRAFISCHE STATIONEN") or z.startswith("Sie wollen uns"):
            return zl[:i]
    return zl


def abrufen(url):
    r = None
    for versuch in range(3):
        try:
            r = requests.get(url, timeout=30, headers={"User-Agent": "Mozilla/5.0 Gedenkbot/1.0"})
            if r.status_code == 200:
                return r
        except Exception:
            r = None
        time.sleep(3)
    return r


paare = []
for name, slug in re.findall(r"\[([^\]]+)\]\(https?://[^)\s]*/biografien/([a-z0-9-]+)\)", text):
    paare.append((name.replace("\\", ""), slug))

if not paare:
    for zeile in text.splitlines():
        z = zeile.strip()
        if len(z) > 1 and " " in z:
            paare.append((z, AUSNAHMEN.get(z, slug_aus_name(z))))

print("Eintraege gefunden:", len(paare))
if not paare:
    raise SystemExit("namen.txt ist leer oder nicht lesbar")

zeilen = []
for name, slug in paare:
    url = BASE + slug
    geboren = gestorben = beruf = geburtsort = sterbeort = ""
    sicher, pruefen, stellen = [], [], []
    status = "ok"
    try:
        r = abrufen(url)
        if r is None:
            status = "Fehler"
        elif r.status_code != 200:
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
            geburtsort = stelle(zl, "geboren")
            sterbeort = stelle(zl, "gestorben")
            kern = schneide(zl)
            stationen = [z for z in kern if re.match(r"^\d{4}\s+\S", z) and len(z) < 60]
            body = " ".join(z for z in kern if "prochen von" not in z and not z.startswith("©"))
            sicher, pruefen, stellen = finde(body, stationen)
            b, stelle_b = bayreuth(body, stationen)
            if slug in BAYREUTH_JA:
                b = "sicher"
            if b == "sicher":
                sicher.append("@wagnerfestival")
            elif b == "pruefen":
                pruefen.append("Bayreuth")
            if stelle_b:
                stellen.append(stelle_b)
            if not geboren and not gestorben:
                status = "keine Daten"
    except Exception:
        status = "Fehler"
    zeilen.append([name, url, beruf, geboren, geburtsort, gestorben, sterbeort,
                   " ".join(sicher), ", ".join(pruefen), " || ".join(stellen), status])
    time.sleep(1)

with open("daten.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow(["name", "url", "beruf", "geboren", "geburtsort", "gestorben", "sterbeort",
                "haeuser_sicher", "haeuser_pruefen", "stellen", "status"])
    w.writerows(zeilen)
print(len(zeilen), "Personen verarbeitet")
