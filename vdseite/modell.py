"""Datenmodell des Baukastens: Projekt → Seiten → Bausteine (Blöcke). Gespeichert als lesbare JSON-Datei (`.vdseite`)."""
import json
import re
import unicodedata
from dataclasses import asdict, dataclass, field
from pathlib import Path

FORMAT = 1

# Bausteine: Name, Beschriftung, Felder (Schlüssel, Art, Beschriftung, Vorgabe/Auswahl). Arten: text, mehr, bild, auswahl, bilder, zahl
BAUSTEINE: dict[str, dict] = {
    "hero": {"name": "Titelbereich", "felder": [("titel", "text", "Titel", "Willkommen"), ("untertitel", "mehr", "Untertitel", ""), ("bild", "bild", "Hintergrundbild", ""),
                                                  ("knopf_text", "text", "Knopf (Text)", ""), ("knopf_link", "text", "Knopf (Link)", "")]},
    "ueberschrift": {"name": "Überschrift", "felder": [("text", "text", "Text", "Überschrift"), ("stufe", "auswahl", "Größe", ("2", "3"))]},
    "text": {"name": "Text", "felder": [("text", "mehr", "Text (leere Zeile = neuer Absatz; **fett**, *kursiv*, [Text](Link))", "Hier steht dein Text."), ("ausrichtung", "auswahl", "Ausrichtung", ("links", "mitte"))]},
    "bild": {"name": "Bild", "felder": [("datei", "bild", "Bild", ""), ("alt", "text", "Bildbeschreibung (wichtig für Sehbehinderte und Suchmaschinen)", ""),
                                        ("unterschrift", "text", "Bildunterschrift", ""), ("breite", "auswahl", "Breite", ("voll", "mittel", "klein"))]},
    "spalten": {"name": "Spalten", "felder": [("spalte1", "mehr", "Spalte 1", ""), ("spalte2", "mehr", "Spalte 2", ""), ("spalte3", "mehr", "Spalte 3 (optional)", "")]},
    "galerie": {"name": "Bildergalerie", "felder": [("bilder", "bilder", "Bilder (je Zeile: Datei | Beschreibung)", "")]},
    "karten": {"name": "Karten", "felder": [("k1_titel", "text", "Karte 1 – Titel", ""), ("k1_text", "mehr", "Karte 1 – Text", ""), ("k1_link", "text", "Karte 1 – Link", ""),
                                            ("k2_titel", "text", "Karte 2 – Titel", ""), ("k2_text", "mehr", "Karte 2 – Text", ""), ("k2_link", "text", "Karte 2 – Link", ""),
                                            ("k3_titel", "text", "Karte 3 – Titel", ""), ("k3_text", "mehr", "Karte 3 – Text", ""), ("k3_link", "text", "Karte 3 – Link", "")]},
    "knopf": {"name": "Knopf", "felder": [("text", "text", "Beschriftung", "Mehr erfahren"), ("link", "text", "Link", ""), ("stil", "auswahl", "Stil", ("primär", "sekundär"))]},
    "kontakt": {"name": "Kontakt", "felder": [("name", "text", "Name / Firma", ""), ("strasse", "text", "Straße und Hausnummer", ""), ("ort", "text", "PLZ und Ort", ""),
                                              ("telefon", "text", "Telefon", ""), ("email", "text", "E-Mail", "")]},
    "trenner": {"name": "Trennlinie", "felder": []},
    "html": {"name": "Eigener HTML-Code", "felder": [("code", "mehr", "HTML (wird unverändert eingefügt – nur für Eigenes, nie fremden Code)", "")]},
}

THEMEN = ("dunkel", "hell", "magazin", "schlicht")
SCHRIFTEN = {"sans": 'system-ui, -apple-system, "Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif',
             "serif": 'Georgia, "Iowan Old Style", "Times New Roman", serif'}


def slug_aus(text: str) -> str:
    """„Über uns / Kontakt“ → „ueber-uns-kontakt“: für Dateinamen und Adressen."""
    text = text.strip().lower()
    for a, b in (("ä", "ae"), ("ö", "oe"), ("ü", "ue"), ("ß", "ss")):
        text = text.replace(a, b)
    text = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", "-", text).strip("-") or "seite"


@dataclass
class Block:
    art: str
    werte: dict = field(default_factory=dict)

    def wert(self, schluessel: str) -> str:
        return str(self.werte.get(schluessel, "") or "")


@dataclass
class Seite:
    titel: str
    slug: str = ""
    beschreibung: str = ""
    navigation: bool = True
    bloecke: list[Block] = field(default_factory=list)

    def __post_init__(self):
        self.slug = slug_aus(self.slug or self.titel)


@dataclass
class Projekt:
    name: str = "Meine Seite"
    thema: str = "dunkel"
    akzent: str = "#2f7df6"
    schrift: str = "sans"
    sprache: str = "de"
    basis_url: str = ""                     # z. B. https://beispiel.de (für Sitemap und kanonische Adressen)
    logo: str = ""
    fusszeile: str = ""
    seiten: list[Seite] = field(default_factory=list)

    def seite(self, slug: str) -> Seite | None:
        return next((s for s in self.seiten if s.slug == slug), None)


def block_neu(art: str) -> Block:
    if art not in BAUSTEINE:
        raise ValueError(f"unbekannter Baustein: {art}")
    werte = {}
    for schluessel, kind, _, vorgabe in BAUSTEINE[art]["felder"]:
        werte[schluessel] = vorgabe[0] if kind == "auswahl" else vorgabe
    return Block(art, werte)


def beispiel_projekt() -> Projekt:
    """Startpunkt für „Neu“: eine Startseite mit Titelbereich, Text und Kontakt, dazu Impressum und Datenschutz zum Ausfüllen."""
    start = Seite("Start", "index", "Willkommen auf meiner Seite", True, [
        Block("hero", {"titel": "Willkommen", "untertitel": "Hier entsteht meine neue Seite.", "knopf_text": "Kontakt", "knopf_link": "kontakt/"}),
        Block("ueberschrift", {"text": "Worum es geht", "stufe": "2"}),
        Block("text", {"text": "Schreibe hier, wer du bist und was du anbietest.\n\nNeue Bausteine fügst du links über „Baustein hinzufügen“ ein.", "ausrichtung": "links"}),
        Block("karten", {"k1_titel": "Erstens", "k1_text": "Eine kurze Beschreibung.", "k2_titel": "Zweitens", "k2_text": "Noch eine.", "k3_titel": "Drittens", "k3_text": "Und eine dritte."}),
    ])
    kontakt = Seite("Kontakt", "kontakt", "So erreichst du mich", True, [Block("ueberschrift", {"text": "Kontakt", "stufe": "2"}), block_neu("kontakt")])
    impressum = Seite("Impressum", "impressum", "Impressum", False, [Block("ueberschrift", {"text": "Impressum", "stufe": "2"}),
                      Block("text", {"text": "Angaben gemäß § 5 DDG – hier Name, Anschrift und Kontakt eintragen. Gewerbliche Seiten brauchen zusätzlich Umsatzsteuer-ID, Registerangaben und Aufsichtsbehörde, soweit zutreffend.", "ausrichtung": "links"})])
    datenschutz = Seite("Datenschutz", "datenschutz", "Datenschutzerklärung", False, [Block("ueberschrift", {"text": "Datenschutzerklärung", "stufe": "2"}),
                        Block("text", {"text": "Hier steht, welche Daten beim Besuch der Seite verarbeitet werden (Server-Logfiles des Anbieters, Kontaktaufnahme, eingebundene Dienste) und welche Rechte Besucher haben.", "ausrichtung": "links"})])
    return Projekt(seiten=[start, kontakt, impressum, datenschutz], fusszeile="© Dein Name")


# ---------- Speichern und Laden ----------

def zu_dict(p: Projekt) -> dict:
    d = asdict(p)
    d["format"] = FORMAT
    return d


def aus_dict(d: dict) -> Projekt:
    if int(d.get("format", 0)) > FORMAT:
        raise ValueError("Die Datei stammt aus einer neueren Version des Baukastens.")
    seiten = []
    for s in d.get("seiten", []):
        bloecke = [Block(str(b["art"]), dict(b.get("werte", {}))) for b in s.get("bloecke", []) if b.get("art") in BAUSTEINE]
        seiten.append(Seite(str(s.get("titel", "Seite")), str(s.get("slug", "")), str(s.get("beschreibung", "")), bool(s.get("navigation", True)), bloecke))
    thema = d.get("thema", "dunkel")
    return Projekt(str(d.get("name", "Meine Seite")), thema if thema in THEMEN else "dunkel", _farbe(d.get("akzent", "#2f7df6")),
                   d.get("schrift", "sans") if d.get("schrift") in SCHRIFTEN else "sans", str(d.get("sprache", "de"))[:8], str(d.get("basis_url", "")).rstrip("/"),
                   str(d.get("logo", "")), str(d.get("fusszeile", "")), seiten)


def _farbe(wert) -> str:
    return wert if isinstance(wert, str) and re.fullmatch(r"#[0-9a-fA-F]{6}", wert) else "#2f7df6"


def speichern(p: Projekt, datei: Path) -> None:
    datei.parent.mkdir(parents=True, exist_ok=True)
    tmp = datei.with_suffix(datei.suffix + ".tmp")
    tmp.write_text(json.dumps(zu_dict(p), ensure_ascii=False, indent=1), encoding="utf-8")
    tmp.replace(datei)


def laden(datei: Path) -> Projekt:
    return aus_dict(json.loads(datei.read_text(encoding="utf-8")))


def bilder_zeilen(text: str) -> list[tuple[str, str]]:
    """„datei.jpg | Beschreibung“ je Zeile → [(datei, alt)]."""
    ergebnis = []
    for zeile in text.splitlines():
        if zeile.strip():
            datei, _, alt = zeile.partition("|")
            ergebnis.append((datei.strip(), alt.strip()))
    return ergebnis
