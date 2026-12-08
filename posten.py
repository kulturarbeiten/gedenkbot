import os, sys, glob, json, time, requests
from PIL import Image

phase = sys.argv[1]
live = os.environ.get("MODUS", "test") == "live"
API = "https://graph.facebook.com/v21.0"

if phase == "vorbereiten":
    os.makedirs("bilder", exist_ok=True)
    for p in glob.glob("vorschau/*.png"):
        name = os.path.basename(p)[:-4]
        Image.open(p).convert("RGB").save(f"bilder/{name}.jpg", quality=95)
    print(len(glob.glob("bilder/*.jpg")), "Bilder vorbereitet")
    sys.exit(0)

token = os.environ.get("META_PAGE_TOKEN", "")
fb_id = os.environ.get("FB_PAGE_ID", "")
# Facebook-Seitenbeiträge brauchen den Schlüssel der Seite. Ist ein persönlicher Schlüssel
# hinterlegt, holen wir daraus den Seitenschlüssel; sonst bleibt es beim hinterlegten.
fb_token = token
try:
    _r = requests.get(f"https://graph.facebook.com/v21.0/{fb_id}",
                      params={"fields": "access_token", "access_token": token}, timeout=30).json()
    if _r.get("access_token"):
        fb_token = _r["access_token"]
except Exception:
    pass
ig_id = os.environ.get("IG_USER_ID", "")
repo = os.environ["GITHUB_REPOSITORY"]
branch = os.environ.get("GITHUB_REF_NAME", "main")

gepostet = set()
if os.path.exists("gepostet.txt"):
    gepostet = set(open("gepostet.txt", encoding="utf-8").read().split())


def pruefe(r, was):
    try:
        daten = r.json()
    except Exception:
        daten = {"raw": r.text[:300]}
    if r.status_code >= 400 or "error" in daten:
        raise RuntimeError(f"{was} fehlgeschlagen: {daten}")
    return daten


for t in sorted(glob.glob("vorschau/*.txt")):
    name = os.path.basename(t)[:-4]
    if name in gepostet:
        print("schon gepostet:", name)
        continue
    text = open(t, encoding="utf-8").read()
    bild = f"https://raw.githubusercontent.com/{repo}/{branch}/bilder/{name}.jpg"
    story = f"bilder/{name}_story.jpg"
    if not live:
        print("TESTMODUS - wuerde posten:", name, "\nBild:", bild, "\n" + text + "\n")
        if os.path.exists(story) or os.path.exists(f"vorschau/{name}_story.png"):
            tg = f"vorschau/{name}.tags"
            print("Story markiert:", open(tg).read() if os.path.exists(tg) else "-")
            print("Story:", f"https://raw.githubusercontent.com/{repo}/{branch}/{story}\n")
        continue
    try:
        c = pruefe(requests.post(f"{API}/{ig_id}/media",
                                 data={"image_url": bild, "caption": text, "access_token": token}),
                   "Instagram-Container")["id"]
        for _ in range(20):
            s = requests.get(f"{API}/{c}", params={"fields": "status_code", "access_token": token}).json()
            if s.get("status_code") == "FINISHED":
                break
            if s.get("status_code") == "ERROR":
                raise RuntimeError(f"Instagram-Verarbeitung: {s}")
            time.sleep(3)
        pruefe(requests.post(f"{API}/{ig_id}/media_publish",
                             data={"creation_id": c, "access_token": token}), "Instagram-Veroeffentlichung")
        print("Instagram OK:", name)
    except Exception as e:
        print("FEHLER bei", name, ":", e)
        sys.exit(1)
    # Sofort vermerken, damit Instagram nie doppelt bekommt, auch wenn Facebook scheitert.
    with open("gepostet.txt", "a", encoding="utf-8") as f:
        f.write(name + "\n")
    try:
        pruefe(requests.post(f"{API}/{fb_id}/photos",
                             data={"url": bild, "message": text, "access_token": fb_token}), "Facebook")
        print("Facebook OK:", name)
    except Exception as e:
        print("FACEBOOK-WARNUNG", name, ":", e)
    if os.path.exists(story):
        surl = f"https://raw.githubusercontent.com/{repo}/{branch}/{story}"
        try:
            tagdatei = f"vorschau/{name}.tags"
            tags = open(tagdatei, encoding="utf-8").read().split() if os.path.exists(tagdatei) else []
            sdaten = {"image_url": surl, "media_type": "STORIES", "access_token": token}
            if tags:
                sdaten["user_tags"] = json.dumps([{"username": h.lstrip("@")} for h in tags])
            sid = pruefe(requests.post(f"{API}/{ig_id}/media", data=sdaten), "Instagram-Story")["id"]
            for _ in range(20):
                s = requests.get(f"{API}/{sid}", params={"fields": "status_code", "access_token": token}).json()
                if s.get("status_code") == "FINISHED":
                    break
                time.sleep(3)
            pruefe(requests.post(f"{API}/{ig_id}/media_publish",
                data={"creation_id": sid, "access_token": token}), "Instagram-Story-Veroeffentlichung")
            print("Instagram-Story OK:", name, ("markiert: " + " ".join(tags)) if tags else "")
            pid = pruefe(requests.post(f"{API}/{fb_id}/photos",
                data={"url": surl, "published": "false", "access_token": fb_token}), "Facebook-Foto")["id"]
            pruefe(requests.post(f"{API}/{fb_id}/photo_stories",
                data={"photo_id": pid, "access_token": fb_token}), "Facebook-Story")
            print("Facebook-Story OK:", name)
        except Exception as e:
            print("STORY-WARNUNG", name, ":", e)
