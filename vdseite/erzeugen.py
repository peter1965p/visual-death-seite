"""Erzeugt aus einem Projekt die statische Webseite: HTML je Seite, eine style.css, kopierte Medien, Sitemap, robots.txt, 404.html.
Keine Skripte, keine Schriften oder Dateien von fremden Servern (datenschutzfreundlich und schnell)."""
import html
import re
import shutil
import zipfile
from pathlib import Path
from urllib.parse import quote

from . import VERSION
from .modell import BAUSTEINE, SCHRIFTEN, Block, Projekt, Seite, bilder_zeilen

THEMA_FARBEN = {
    #            Hintergrund, Fläche, Text, gedämpft, Rand
    "dunkel": ("#0c0e13", "#161a23", "#e7e8ec", "#9aa0b0", "#2a2f3c", "dark"),
    "hell": ("#ffffff", "#f3f5f9", "#1b1e26", "#5b6275", "#dde1ea", "light"),
    "magazin": ("#faf7f2", "#efe9de", "#241f1a", "#6b6155", "#d9cfbe", "light"),
    "schlicht": ("#fcfcfc", "#ffffff", "#222222", "#6a6a6a", "#e4e4e4", "light"),
}
SCHEMA = re.compile(r"^(https?://|mailto:|tel:|#)", re.I)


def esc(text) -> str:
    return html.escape(str(text), quote=True)


def hell_oder_dunkel(hexfarbe: str) -> str:
    r, g, b = (int(hexfarbe[i:i + 2], 16) for i in (1, 3, 5))
    return "#111111" if (0.299 * r + 0.587 * g + 0.114 * b) > 150 else "#ffffff"


def link_fuer(ziel: str, tiefe: int) -> str:
    """Webadressen, mailto:, tel: und Anker bleiben; alles andere ist ein Pfad im Projekt (z. B. „kontakt/“) und bekommt je nach Seitentiefe „../“ davor.
    Gefährliche Schemata (javascript:, data:, vbscript:, file:) ergeben „#“."""
    ziel = ziel.strip()
    if not ziel:
        return "#"
    if SCHEMA.match(ziel):
        return ziel
    if re.match(r"^[a-z][a-z0-9+.-]*:", ziel, re.I) or ziel.startswith("//"):
        return "#"
    return "../" * tiefe + ziel.lstrip("/")


def markup(text: str, tiefe: int) -> str:
    """Kleine Auszeichnung: Absätze, **fett**, *kursiv*, [Text](Link). Erst alles entschärfen, dann auszeichnen."""
    absaetze = []
    for teil in re.split(r"\n\s*\n", text.strip()):
        if not teil.strip():
            continue
        t = esc(teil.strip())
        t = re.sub(r"\[([^\]]+)\]\(([^)\s]+)\)", lambda m: f'<a href="{esc(link_fuer(html.unescape(m.group(2)), tiefe))}">{m.group(1)}</a>', t)
        t = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", t)
        t = re.sub(r"(?<![*\w])\*(?!\s)(.+?)(?<!\s)\*(?!\w)", r"<em>\1</em>", t)
        absaetze.append("<p>" + t.replace("\n", "<br>") + "</p>")
    return "\n".join(absaetze)


def medium(name: str, tiefe: int) -> str:
    return "../" * tiefe + "medien/" + quote(Path(name).name)


def block_html(b: Block, tiefe: int) -> str:
    w = b.wert
    if b.art == "hero":
        stil = f' style="background-image:linear-gradient(rgba(0,0,0,.45),rgba(0,0,0,.45)),url(\'{esc(medium(w("bild"), tiefe))}\')"' if w("bild") else ""
        knopf = f'<p><a class="knopf" href="{esc(link_fuer(w("knopf_link"), tiefe))}">{esc(w("knopf_text"))}</a></p>' if w("knopf_text") else ""
        klasse = "hero mit-bild" if w("bild") else "hero"
        sub = f"<p class=\"untertitel\">{esc(w('untertitel')).replace(chr(10), '<br>')}</p>" if w("untertitel") else ""
        return f'<section class="{klasse}"{stil}><div class="innen"><h1>{esc(w("titel"))}</h1>{sub}{knopf}</div></section>'
    if b.art == "ueberschrift":
        stufe = 3 if w("stufe") == "3" else 2
        return f'<div class="innen"><h{stufe}>{esc(w("text"))}</h{stufe}></div>'
    if b.art == "text":
        klasse = "text mitte" if w("ausrichtung") == "mitte" else "text"
        return f'<div class="innen {klasse}">{markup(w("text"), tiefe)}</div>'
    if b.art == "bild":
        if not w("datei"):
            return ""
        breite = {"voll": "voll", "mittel": "mittel", "klein": "klein"}.get(w("breite"), "voll")
        unter = f"<figcaption>{esc(w('unterschrift'))}</figcaption>" if w("unterschrift") else ""
        return f'<div class="innen"><figure class="bild {breite}"><img src="{esc(medium(w("datei"), tiefe))}" alt="{esc(w("alt"))}" loading="lazy">{unter}</figure></div>'
    if b.art == "spalten":
        spalten = [w(k) for k in ("spalte1", "spalte2", "spalte3") if w(k).strip()]
        if not spalten:
            return ""
        return f'<div class="innen spalten s{len(spalten)}">' + "".join(f'<div class="spalte">{markup(s, tiefe)}</div>' for s in spalten) + "</div>"
    if b.art == "galerie":
        bilder = bilder_zeilen(w("bilder"))
        if not bilder:
            return ""
        return '<div class="innen galerie">' + "".join(f'<a href="{esc(medium(d, tiefe))}"><img src="{esc(medium(d, tiefe))}" alt="{esc(alt)}" loading="lazy"></a>' for d, alt in bilder) + "</div>"
    if b.art == "karten":
        karten = []
        for i in (1, 2, 3):
            titel, text, ziel = w(f"k{i}_titel"), w(f"k{i}_text"), w(f"k{i}_link")
            if not (titel or text):
                continue
            kopf = f"<h3>{esc(titel)}</h3>" if titel else ""
            inhalt = f'<div class="karte">{kopf}{markup(text, tiefe)}</div>'
            karten.append(f'<a class="karte-link" href="{esc(link_fuer(ziel, tiefe))}">{inhalt}</a>' if ziel else inhalt)
        return '<div class="innen karten">' + "".join(karten) + "</div>" if karten else ""
    if b.art == "knopf":
        klasse = "knopf zweit" if w("stil") == "sekundär" else "knopf"
        return f'<div class="innen"><p><a class="{klasse}" href="{esc(link_fuer(w("link"), tiefe))}">{esc(w("text"))}</a></p></div>'
    if b.art == "kontakt":
        zeilen = [f"<strong>{esc(w('name'))}</strong>" if w("name") else "", esc(w("strasse")), esc(w("ort"))]
        if w("telefon"):
            nummer = re.sub(r"[^\d+]", "", w("telefon"))
            zeilen.append(f'Telefon: <a href="tel:{esc(nummer)}">{esc(w("telefon"))}</a>')
        if w("email"):
            zeilen.append(f'E-Mail: <a href="mailto:{esc(w("email"))}">{esc(w("email"))}</a>')
        return '<div class="innen"><address>' + "<br>".join(z for z in zeilen if z) + "</address></div>"
    if b.art == "trenner":
        return '<div class="innen"><hr></div>'
    if b.art == "html":
        return f'<div class="innen">{w("code")}</div>'
    return ""


def css(p: Projekt) -> str:
    bg, flaeche, text, gedaempft, rand, schema = THEMA_FARBEN.get(p.thema, THEMA_FARBEN["dunkel"])
    auf = hell_oder_dunkel(p.akzent)
    schrift = SCHRIFTEN.get(p.schrift, SCHRIFTEN["sans"])
    magazin = p.thema == "magazin"
    return f""":root {{ color-scheme: {schema}; --bg: {bg}; --flaeche: {flaeche}; --text: {text}; --gedaempft: {gedaempft}; --rand: {rand}; --akzent: {p.akzent}; --auf-akzent: {auf}; --radius: {"4px" if p.thema == "schlicht" else "14px"}; }}
* {{ box-sizing: border-box; }}
html {{ scroll-behavior: smooth; }}
body {{ margin: 0; background: var(--bg); color: var(--text); font: 17px/1.65 {schrift}; }}
a {{ color: var(--akzent); }}
img {{ max-width: 100%; height: auto; }}
.sprung {{ position: absolute; left: -999px; }} .sprung:focus {{ left: 8px; top: 8px; background: var(--flaeche); padding: 8px 12px; z-index: 10; }}
header.kopf {{ border-bottom: 1px solid var(--rand); background: var(--flaeche); }}
header.kopf .innen {{ display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: 8px 24px; padding-top: 14px; padding-bottom: 14px; }}
.marke {{ font-weight: 700; font-size: 1.15em; color: var(--text); text-decoration: none; display: inline-flex; align-items: center; gap: 10px; }}
.marke img {{ height: 38px; width: auto; }}
nav ul {{ list-style: none; margin: 0; padding: 0; display: flex; flex-wrap: wrap; gap: 4px 20px; }}
nav a {{ color: var(--text); text-decoration: none; padding: 4px 0; border-bottom: 2px solid transparent; }}
nav a:hover, nav a[aria-current="page"] {{ border-bottom-color: var(--akzent); }}
.innen {{ max-width: 960px; margin: 0 auto; padding: 0 24px; }}
main > .innen {{ margin-top: 20px; margin-bottom: 20px; }}
h1, h2, h3 {{ line-height: 1.25; {"font-family: Georgia, serif;" if magazin else ""} }}
h2 {{ font-size: 1.8em; margin: 1.4em 0 .4em; }} h3 {{ font-size: 1.25em; margin: 1em 0 .3em; }}
.hero {{ padding: 88px 0; text-align: center; background: linear-gradient(135deg, var(--flaeche), var(--bg)); border-bottom: 1px solid var(--rand); }}
.hero.mit-bild {{ background-size: cover; background-position: center; color: #fff; }}
.hero h1 {{ font-size: clamp(2em, 6vw, 3.4em); margin: 0 0 .3em; }}
.hero .untertitel {{ font-size: 1.25em; color: var(--gedaempft); margin: 0 0 1.2em; }} .hero.mit-bild .untertitel {{ color: #e8e8e8; }}
.knopf {{ display: inline-block; background: var(--akzent); color: var(--auf-akzent); padding: 12px 26px; border-radius: var(--radius); text-decoration: none; font-weight: 600; }}
.knopf:hover {{ filter: brightness(1.1); }} .knopf.zweit {{ background: transparent; color: var(--akzent); border: 2px solid var(--akzent); }}
.text.mitte {{ text-align: center; }}
figure.bild {{ margin: 24px auto; text-align: center; }} figure.bild img {{ border-radius: var(--radius); }}
figure.bild.mittel {{ max-width: 640px; }} figure.bild.klein {{ max-width: 340px; }}
figcaption {{ color: var(--gedaempft); font-size: .9em; margin-top: 6px; }}
.spalten {{ display: grid; gap: 28px; }} .spalten.s2 {{ grid-template-columns: repeat(2, 1fr); }} .spalten.s3 {{ grid-template-columns: repeat(3, 1fr); }}
.galerie {{ display: grid; grid-template-columns: repeat(auto-fill, minmax(200px, 1fr)); gap: 12px; }} .galerie img {{ width: 100%; aspect-ratio: 4/3; object-fit: cover; border-radius: var(--radius); }}
.karten {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(240px, 1fr)); gap: 20px; margin-top: 24px; margin-bottom: 24px; }}
.karte {{ background: var(--flaeche); border: 1px solid var(--rand); border-radius: var(--radius); padding: 22px; height: 100%; }} .karte h3 {{ margin-top: 0; color: var(--akzent); }}
.karte-link {{ text-decoration: none; color: inherit; }} .karte-link:hover .karte {{ border-color: var(--akzent); }}
address {{ font-style: normal; line-height: 1.8; }}
hr {{ border: 0; border-top: 1px solid var(--rand); margin: 28px 0; }}
footer.fuss {{ border-top: 1px solid var(--rand); background: var(--flaeche); color: var(--gedaempft); margin-top: 48px; font-size: .92em; }}
footer.fuss .innen {{ padding-top: 22px; padding-bottom: 22px; display: flex; flex-wrap: wrap; gap: 8px 24px; justify-content: space-between; }}
footer.fuss a {{ color: var(--gedaempft); }}
@media (max-width: 700px) {{ .spalten.s2, .spalten.s3 {{ grid-template-columns: 1fr; }} .hero {{ padding: 56px 0; }} }}
@media print {{ header.kopf nav, footer.fuss {{ display: none; }} body {{ background: #fff; color: #000; }} }}
"""


def seiten_adresse(s: Seite) -> str:
    return "index.html" if s.slug == "index" else f"{s.slug}/"


def seite_html(p: Projekt, s: Seite) -> str:
    tiefe = 0 if s.slug == "index" else 1
    pre = "../" * tiefe
    nav = []
    for n in p.seiten:
        if n.navigation:
            aktuell = ' aria-current="page"' if n.slug == s.slug else ""
            nav.append(f'<li><a href="{pre}{esc(seiten_adresse(n))}"{aktuell}>{esc(n.titel)}</a></li>')
    marke = (f'<img src="{esc(medium(p.logo, tiefe))}" alt="">' if p.logo else "") + f"<span>{esc(p.name)}</span>"
    fuss_links = "".join(f'<a href="{pre}{esc(seiten_adresse(n))}">{esc(n.titel)}</a> ' for n in p.seiten if n.slug in ("impressum", "datenschutz"))
    titel = p.name if s.slug == "index" else f"{s.titel} – {p.name}"
    kanon = f'<link rel="canonical" href="{esc(p.basis_url + "/" + ("" if s.slug == "index" else s.slug + "/"))}">' if p.basis_url else ""
    beschr = f'<meta name="description" content="{esc(s.beschreibung)}">' if s.beschreibung else ""
    koerper = "\n".join(h for h in (block_html(b, tiefe) for b in s.bloecke) if h)
    return f"""<!doctype html>
<html lang="{esc(p.sprache)}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(titel)}</title>
{beschr}
<meta property="og:title" content="{esc(titel)}">
<meta property="og:type" content="website">
{kanon}
<link rel="stylesheet" href="{pre}style.css">
<meta name="generator" content="Visual Death Seite {VERSION}">
</head>
<body>
<a class="sprung" href="#inhalt">Zum Inhalt springen</a>
<header class="kopf"><div class="innen"><a class="marke" href="{pre}index.html">{marke}</a><nav aria-label="Hauptmenü"><ul>{''.join(nav)}</ul></nav></div></header>
<main id="inhalt">
{koerper}
</main>
<footer class="fuss"><div class="innen"><span>{esc(p.fusszeile)}</span><span>{fuss_links}</span></div></footer>
</body>
</html>
"""


def verwendete_medien(p: Projekt) -> set[str]:
    namen = set()
    if p.logo:
        namen.add(p.logo)
    for s in p.seiten:
        for b in s.bloecke:
            for schluessel, art, _, _ in BAUSTEINE[b.art]["felder"]:
                if art == "bild" and b.wert(schluessel):
                    namen.add(b.wert(schluessel))
                elif art == "bilder":
                    namen.update(d for d, _ in bilder_zeilen(b.wert(schluessel)))
    return {Path(n).name for n in namen if n}


def exportieren(p: Projekt, projektordner: Path, ziel: Path) -> list[str]:
    """Die Seite in `ziel` schreiben (Ordner wird angelegt; es werden nur Dateien dieser Seite überschrieben, nichts anderes gelöscht).
    Gibt die geschriebenen Pfade (relativ) zurück."""
    ziel.mkdir(parents=True, exist_ok=True)
    geschrieben = []

    def schreiben(rel: str, inhalt: str):
        pfad = ziel / rel
        pfad.parent.mkdir(parents=True, exist_ok=True)
        pfad.write_text(inhalt, encoding="utf-8")
        geschrieben.append(rel)

    schreiben("style.css", css(p))
    for s in p.seiten:
        schreiben("index.html" if s.slug == "index" else f"{s.slug}/index.html", seite_html(p, s))
    schreiben("404.html", seite_html(p, Seite("Seite nicht gefunden", "404", "", False, [
        Block("hero", {"titel": "Seite nicht gefunden", "untertitel": "Diese Adresse gibt es nicht (mehr).", "knopf_text": "Zur Startseite", "knopf_link": "index.html"})])).replace('href="../', 'href="/').replace('src="../', 'src="/'))
    for name in sorted(verwendete_medien(p)):
        quelle = projektordner / "medien" / name
        if quelle.is_file():
            (ziel / "medien").mkdir(exist_ok=True)
            shutil.copy2(quelle, ziel / "medien" / name)
            geschrieben.append(f"medien/{name}")
    if p.basis_url:
        urls = "".join(f"<url><loc>{esc(p.basis_url + '/' + ('' if s.slug == 'index' else s.slug + '/'))}</loc></url>" for s in p.seiten)
        schreiben("sitemap.xml", f'<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">{urls}</urlset>\n')
        schreiben("robots.txt", f"User-agent: *\nAllow: /\nSitemap: {p.basis_url}/sitemap.xml\n")
    else:
        schreiben("robots.txt", "User-agent: *\nAllow: /\n")
    return geschrieben


def als_zip(ziel_ordner: Path, zip_datei: Path) -> None:
    with zipfile.ZipFile(zip_datei, "w", zipfile.ZIP_DEFLATED) as z:
        for datei in sorted(ziel_ordner.rglob("*")):
            if datei.is_file():
                z.write(datei, datei.relative_to(ziel_ordner).as_posix())


def pruefen(p: Projekt, projektordner: Path) -> list[str]:
    """Hinweise vor dem Veröffentlichen (keine Fehler, die den Export verhindern)."""
    hinweise = []
    slugs = [s.slug for s in p.seiten]
    if "index" not in slugs:
        hinweise.append("Es gibt keine Startseite (Adresse „index“).")
    for slug in {x for x in slugs if slugs.count(x) > 1}:
        hinweise.append(f"Die Adresse „{slug}“ ist doppelt vergeben.")
    if "impressum" not in slugs:
        hinweise.append("Es fehlt eine Seite „Impressum“ (für geschäftliche und die meisten privaten öffentlichen Seiten in Deutschland Pflicht).")
    if "datenschutz" not in slugs:
        hinweise.append("Es fehlt eine Seite „Datenschutz“.")
    for s in p.seiten:
        if not s.beschreibung.strip():
            hinweise.append(f"Seite „{s.titel}“: keine Beschreibung für Suchmaschinen.")
        for b in s.bloecke:
            if b.art == "bild" and b.wert("datei") and not b.wert("alt").strip():
                hinweise.append(f"Seite „{s.titel}“: ein Bild hat keine Bildbeschreibung.")
            if b.art == "galerie":
                for d, alt in bilder_zeilen(b.wert("bilder")):
                    if not alt:
                        hinweise.append(f"Seite „{s.titel}“: Galeriebild „{d}“ ohne Beschreibung.")
            if b.art == "html":
                hinweise.append(f"Seite „{s.titel}“: enthält eigenen HTML-Code – prüfe, ob er keine fremden Dienste (Tracking, Karten) einbindet.")
    for name in verwendete_medien(p):
        datei = projektordner / "medien" / name
        if not datei.is_file():
            hinweise.append(f"Datei „{name}“ fehlt im Ordner „medien“.")
        elif datei.stat().st_size > 2 * 1024 * 1024:
            hinweise.append(f"Bild „{name}“ ist über 2 MB groß – die Seite lädt langsam.")
    return hinweise
