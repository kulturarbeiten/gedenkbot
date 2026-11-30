import csv, os
from datetime import date, datetime
from zoneinfo import ZoneInfo
from PIL import Image, ImageDraw, ImageFont

MONATE = ["Januar", "Februar", "März", "April", "Mai", "Juni", "Juli",
          "August", "September", "Oktober", "November", "Dezember"]
SERIF_B = "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf"
SERIF = "/usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf"
W, H = 1080, 1350

eingabe = os.environ.get("DATUM", "").strip()
heute = date.fromisoformat(eingabe) if eingabe else datetime.now(ZoneInfo("Europe/Berlin")).date()


def parse(s):
    try:
        return datetime.strptime(s.strip(), "%d.%m.%Y").date()
    except Exception:
        return None


def font(pfad, groesse):
    try:
        return ImageFont.truetype(pfad, groesse)
    except Exception:
        return ImageFont.load_default()


def umbruch(d, text, f, breite):
    zeilen, akt = [], ""
    for wort in text.split():
        t = (akt + " " + wort).strip()
        if d.textlength(t, font=f) <= breite:
            akt = t
        else:
            zeilen.append(akt)
            akt = wort
    if akt:
        zeilen.append(akt)
    return zeilen


def datum_text(d):
    return f"{d.day}. {MONATE[d.month - 1]} {d.year}"


def kachel(typ, name, datum, beruf, ort, pfad):
    img = Image.new("RGB", (W, H), "white")
    d = ImageDraw.Draw(img)
    mitte = W // 2
    y = 150
    kopf = "GEBURTSTAG" if typ == "geburtstag" else "TODESTAG"
    d.text((mitte, y), kopf, font=font(SERIF, 38), fill="#555555", anchor="mm")
    y += 80
    d.line((mitte - 60, y, mitte + 60, y), fill="black", width=3)
    y += 110
    fn = font(SERIF_B, 84)
    for z in umbruch(d, name, fn, 900):
        d.text((mitte, y), z, font=fn, fill="black", anchor="mm")
        y += 105
    y += 30
    d.text((mitte, y), datum, font=font(SERIF, 50), fill="black", anchor="mm")
    y += 90
    fk = font(SERIF, 38)
    for t in (beruf, ("in " + ort) if ort else ""):
        for z in umbruch(d, t, fk, 900) if t else []:
            d.text((mitte, y), z, font=fk, fill="#444444", anchor="mm")
            y += 55
    if os.path.exists("logo.jpg"):
        lg = Image.open("logo.jpg").convert("RGB")
        lg.thumbnail((620, 260))
        img.paste(lg, ((W - lg.width) // 2, H - lg.height - 90))
    img.save(pfad)


os.makedirs("vorschau", exist_ok=True)
anzahl = 0
with open("daten.csv", encoding="utf-8") as f:
    for row in csv.DictReader(f):
        if row["status"] != "ok":
            continue
        beruf = ", ".join(x.strip().capitalize() for x in row["beruf"].split(",") if x.strip())
        slug = row["url"].rsplit("/", 1)[1]
        for typ, feld, ortfeld in (("geburtstag", "geboren", "geburtsort"),
                                   ("todestag", "gestorben", "sterbeort")):
            d = parse(row[feld])
            if not d or (d.month, d.day) != (heute.month, heute.day) or d.year >= heute.year:
                continue
            n = heute.year - d.year
            ort = row[ortfeld].strip()
            ortsatz = f" in {ort}" if ort else ""
            if typ == "geburtstag":
                kern = f"Heute vor {n} Jahren wurde {row['name']}{ortsatz} geboren."
            else:
                kern = f"Heute vor {n} Jahren, am {datum_text(d)}, starb {row['name']}{ortsatz}."
            zeilen = [kern, ""]
            if beruf:
                zeilen += [beruf, ""]
            zeilen += ["Zur Biografie: " + row["url"], "", "#VerstummteStimmen #Gedenken"]
            basis = f"vorschau/{heute.isoformat()}_{slug}_{typ}"
            with open(basis + ".txt", "w", encoding="utf-8") as t:
                t.write("\n".join(zeilen))
            kachel(typ, row["name"], datum_text(d), beruf, ort, basis + ".png")
            anzahl += 1
print(heute, "-", anzahl, "Vorschau(en) erstellt")
Schritt 4: Workflow für die Vorschau
Legen Sie die Datei .github/workflows/vorschau.yml an:

yaml
name: Vorschau

on:
  workflow_dispatch:
    inputs:
      datum:
        description: "Datum JJJJ-MM-TT (leer = heute)"
        required: false
        default: ""

jobs:
  vorschau:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with:
          python-version: "3.12"
      - run: pip install pillow
      - run: python bot.py
        env:
          DATUM: ${{ inputs.datum }}
      - uses: actions/upload-artifact@v4
        with:
          name: vorschau
          path: vorschau/
          if-no-files-found: warn
