import csv, os, re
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


# Story-Markierungen: Haus der Vertreibung (vertreibung.csv, Spalte ort) -> Instagram-Konto
ORT_HAEUSER = [
    (r"darmstadt", "@staatstheaterdarmstadt"),
    (r"staatsoper wien|^wien$", "@wienerstaatsoper"),
    (r"städtische oper berlin", "@deutscheoperberlin"),
    (r"staatsoper münchen", "@bayerischestaatsoper"),
    (r"frankfurter oper", "@oper_frankfurt"),
    (r"hannover", "@staatsoperhannover"),
    (r"düsseldorfer oper", "@operamrhein"),
    (r"barmen-elberfeld", "@operwuppertal"),
    (r"staatsoper berlin|unter den linden|krolloper", "@staatsoperberlin"),
    (r"hamburg", "@staatsoperhamburg"),
    (r"semperoper|staatsoper dresden|oper dresden|staatskapelle|orchesterschule dresden|staatstheater dresden", "@semperoper"),
    (r"schauspielhaus|staatsschauspiel|staatstheater dresden", "@staatsschauspieldresden"),
    (r"(staatstheater|landestheater|oper) stuttgart|stuttgarter oper", "@diestaatstheaterstuttgart"),
    (r"bayreuth", "@wagnerfestival"),
]


def story_tags(handles, vt):
    tags = list(handles)
    ort = (vt or {}).get("ort", "").lower()
    for muster, konto in ORT_HAEUSER:
        if ort and re.search(muster, ort) and konto not in tags:
            tags.append(konto)
    return tags


VERTREIBUNG = {}
if os.path.exists("vertreibung.csv"):
    with open("vertreibung.csv", encoding="utf-8") as vf:
        VERTREIBUNG = {r["slug"]: r for r in csv.DictReader(vf)}


def kachel(typ, name, datum, beruf, ort, pfad, vt=None):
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
    vorsatz = "geboren in " if typ == "geburtstag" else "gestorben in "
    for t in (beruf, (vorsatz + ort) if ort else ""):
        if not t:
            continue
        for z in umbruch(d, t, fk, 900):
            d.text((mitte, y), z, font=fk, fill="#444444", anchor="mm")
            y += 55
    # Vertreibung: Zeitpunkt, Bühne, Begründung (aus vertreibung.csv, von Hand korrigierbar)
    vt = vt or {}
    zeilen_vt = [x.strip() for x in (vt.get("zeitpunkt", ""), vt.get("ort", ""), vt.get("grund", "")) if x and x.strip()]
    if zeilen_vt:
        y += 45
        d.line((mitte - 60, y, mitte + 60, y), fill="black", width=2)
        y += 55
        d.text((mitte, y), "VERTRIEBEN", font=font(SERIF, 30), fill="#555555", anchor="mm")
        y += 60
        fv = font(SERIF, 36)
        for t in zeilen_vt:
            for z in umbruch(d, t, fv, 900):
                d.text((mitte, y), z, font=fv, fill="#222222", anchor="mm")
                y += 50
    logo_max = max(120, min(260, H - 90 - (y + 40)))
    for logo_name in ("logo.png", "logo.jpg"):
        if os.path.exists(logo_name):
            lg = Image.open(logo_name).convert("RGBA")
            lg.thumbnail((620, logo_max))
            img.paste(lg, ((W - lg.width) // 2, H - lg.height - 90), lg)
            break
    img.save(pfad)
    # Story 1080x1920: dieselbe Kachel mittig, darunter der Hinweis auf die Biografie
    st = Image.new("RGB", (W, 1920), "white")
    st.paste(img, (0, 250))
    ds = ImageDraw.Draw(st)
    ds.line((W // 2 - 60, 1690, W // 2 + 60, 1690), fill="black", width=2)
    ds.text((W // 2, 1750), "Biografie auf verstummte-stimmen.de", font=font(SERIF, 36), fill="#444444", anchor="mm")
    st.save(pfad[:-4] + "_story.png")


os.makedirs("vorschau", exist_ok=True)
# Nachträge (Datum liegt nicht auf heute): "Am 2. Dezember vor … Jahren" statt "Heute vor …"
tag = "Heute" if heute == datetime.now(ZoneInfo("Europe/Berlin")).date() else f"Am {heute.day}. {MONATE[heute.month - 1]}"
anzahl = 0
pruefen = []
with open("daten.csv", encoding="utf-8") as f:
    for row in csv.DictReader(f):
        if row["status"] != "ok":
            continue
        beruf = ", ".join(x.strip().capitalize() for x in row["beruf"].split(",") if x.strip())
        slug = row["url"].rsplit("/", 1)[1]
        handles = row.get("haeuser_sicher", "").split()
        offen = row.get("haeuser_pruefen", "").strip()
        for typ, feld, ortfeld in (("geburtstag", "geboren", "geburtsort"),
                                   ("todestag", "gestorben", "sterbeort")):
            d = parse(row[feld])
            if not d or (d.month, d.day) != (heute.month, heute.day) or d.year >= heute.year:
                continue
            n = heute.year - d.year
            ort = row[ortfeld].strip()
            ortsatz = f" in {ort}" if ort else ""
            if typ == "geburtstag":
                kern = f"{tag} vor {n} Jahren wurde {row['name']}{ortsatz} geboren."
            else:
                kern = (f"Heute vor {n} Jahren, am {datum_text(d)}, starb {row['name']}{ortsatz}." if tag == "Heute"
                        else f"Am {datum_text(d)}, vor {n} Jahren, starb {row['name']}{ortsatz}.")
            zeilen = [kern, ""]
            if beruf:
                zeilen += [beruf, ""]
            zeilen += ["Zur Biografie: " + row["url"], ""]
            if handles:
                zeilen += ["Wirkungsstätte: " + " ".join(handles), ""]
            elif offen:
                pruefen.append(row["name"] + " -> " + offen)
            zeilen += ["#VerstummteStimmen #Gedenken"]
            basis = f"vorschau/{heute.isoformat()}_{slug}_{typ}"
            with open(basis + ".txt", "w", encoding="utf-8") as t:
                t.write("\n".join(zeilen))
            # Markierungen für die Story: die gesicherten Wirkungsstätten
            with open(basis + ".tags", "w", encoding="utf-8") as tg:
                tg.write(" ".join(story_tags(handles, VERTREIBUNG.get(slug))))
            kachel(typ, row["name"], datum_text(d), beruf, ort, basis + ".png", VERTREIBUNG.get(slug))
            anzahl += 1
print(heute, "-", anzahl, "Vorschau(en) erstellt")
print("Haus bitte pruefen:", pruefen)
