import json
import os
import sys
import tempfile
import unittest
import zipfile
from html.parser import HTMLParser
from pathlib import Path

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from vdseite import erzeugen, modell  # noqa: E402
from vdseite.modell import Block, Projekt, Seite  # noqa: E402


class Pruefer(HTMLParser):
    """Sammelt Tags und Attribute, erkennt unausgeglichene Tags."""
    LEER = {"meta", "link", "img", "br", "hr", "input"}

    def __init__(self):
        super().__init__()
        self.stack, self.fehler, self.tags, self.attrs = [], [], [], []

    def handle_starttag(self, tag, attrs):
        self.tags.append(tag)
        self.attrs += [(tag, k, v) for k, v in attrs]
        if tag not in self.LEER:
            self.stack.append(tag)

    def handle_endtag(self, tag):
        if tag in self.LEER:
            return
        if not self.stack or self.stack[-1] != tag:
            self.fehler.append(f"</{tag}> statt {self.stack[-1:]}")
        else:
            self.stack.pop()


def zerlegen(html_text):
    p = Pruefer()
    p.feed(html_text)
    p.close()
    return p


class Modell(unittest.TestCase):
    def test_slug(self):
        self.assertEqual(modell.slug_aus("Über uns / Kontakt!"), "ueber-uns-kontakt")
        self.assertEqual(modell.slug_aus("Straße"), "strasse")
        self.assertEqual(modell.slug_aus("???"), "seite")
        self.assertEqual(modell.slug_aus("../../etc"), "etc")

    def test_speichern_laden_rundlauf(self):
        p = modell.beispiel_projekt()
        p.akzent, p.thema, p.basis_url = "#ff9a2e", "magazin", "https://beispiel.de"
        with tempfile.TemporaryDirectory() as t:
            d = Path(t) / "a.vdseite"
            modell.speichern(p, d)
            q = modell.laden(d)
            self.assertEqual(modell.zu_dict(q), modell.zu_dict(p))
            self.assertEqual(q.basis_url, "https://beispiel.de")
            d.write_text(json.dumps({**modell.zu_dict(p), "basis_url": "https://beispiel.de///"}))
            self.assertEqual(modell.laden(d).basis_url, "https://beispiel.de")      # Schrägstriche am Ende fallen weg

    def test_kaputte_werte_werden_entschaerft(self):
        d = {"thema": "gibtsnicht", "akzent": "rot; background:url(x)", "schrift": "comic", "seiten": [{"titel": "A", "slug": "../x", "bloecke": [{"art": "kaboom"}, {"art": "text", "werte": {"text": "ok"}}]}]}
        p = modell.aus_dict(d)
        self.assertEqual((p.thema, p.akzent, p.schrift), ("dunkel", "#2f7df6", "sans"))
        self.assertEqual(p.seiten[0].slug, "x")
        self.assertEqual([b.art for b in p.seiten[0].bloecke], ["text"])

    def test_neuere_datei_wird_abgelehnt(self):
        with self.assertRaises(ValueError):
            modell.aus_dict({"format": 99})

    def test_jeder_baustein_hat_vorgaben(self):
        for art in modell.BAUSTEINE:
            b = modell.block_neu(art)
            self.assertEqual(set(b.werte), {f[0] for f in modell.BAUSTEINE[art]["felder"]})


class Erzeugen(unittest.TestCase):
    def test_beispielprojekt_ergibt_gueltiges_html_fuer_jedes_thema(self):
        p = modell.beispiel_projekt()
        for thema in modell.THEMEN:
            p.thema = thema
            for s in p.seiten:
                z = zerlegen(erzeugen.seite_html(p, s))
                self.assertEqual((z.fehler, z.stack), ([], []), f"{thema}/{s.slug}")
                self.assertIn("main", z.tags)
            self.assertIn("--akzent: #2f7df6", erzeugen.css(p))

    def test_alle_bausteine_zusammen(self):
        p = Projekt(seiten=[Seite("Index", "index", "", True, [modell.block_neu(a) for a in modell.BAUSTEINE])])
        p.seiten[0].bloecke[2].werte["datei"] = "x.jpg"
        z = zerlegen(erzeugen.seite_html(p, p.seiten[0]))
        self.assertEqual((z.fehler, z.stack), ([], []))

    def test_markup_entschaerft_html_und_gefaehrliche_links(self):
        h = erzeugen.markup('<script>alert(1)</script> **fett** und *schräg* [ok](https://a.de) [böse](javascript:alert(1)) [data](data:text/html,x)', 0)
        self.assertNotIn("<script>", h)
        self.assertIn("&lt;script&gt;", h)
        self.assertIn("<strong>fett</strong>", h)
        self.assertIn("<em>schräg</em>", h)
        self.assertIn('href="https://a.de"', h)
        self.assertNotIn("javascript:", h)
        self.assertNotIn("data:", h)

    def test_absaetze_und_umbrueche(self):
        self.assertEqual(erzeugen.markup("a\nb\n\nc", 0), "<p>a<br>b</p>\n<p>c</p>")

    def test_links_je_nach_seitentiefe(self):
        f = erzeugen.link_fuer
        self.assertEqual(f("kontakt/", 0), "kontakt/")
        self.assertEqual(f("kontakt/", 1), "../kontakt/")
        self.assertEqual(f("https://a.de", 1), "https://a.de")
        self.assertEqual(f("mailto:a@b.de", 1), "mailto:a@b.de")
        self.assertEqual(f("#oben", 1), "#oben")
        for boese in ("javascript:alert(1)", "JaVaScRiPt:1", "data:text/html,x", "vbscript:x", "file:///etc/passwd", "//evil.de/x"):
            self.assertEqual(f(boese, 1), "#", boese)
        self.assertEqual(f("", 0), "#")

    def test_eingaben_werden_ueberall_maskiert(self):
        boese = '"><img src=x onerror=alert(1)>'
        p = Projekt(name=boese, fusszeile=boese, seiten=[Seite(boese, "index", boese, True, [
            Block("hero", {"titel": boese, "untertitel": boese, "knopf_text": boese, "knopf_link": boese, "bild": boese}),
            Block("ueberschrift", {"text": boese, "stufe": "2"}), Block("bild", {"datei": boese, "alt": boese, "unterschrift": boese, "breite": "voll"}),
            Block("kontakt", {"name": boese, "strasse": boese, "ort": boese, "telefon": boese, "email": boese}),
            Block("galerie", {"bilder": f"{boese} | {boese}"}), Block("karten", {"k1_titel": boese, "k1_text": boese, "k1_link": boese})])])
        z = zerlegen(erzeugen.seite_html(p, p.seiten[0]))
        self.assertNotIn("onerror", [k for _, k, _ in z.attrs])
        self.assertEqual(z.tags.count("img"), 2)                  # genau Bild + Galeriebild, kein eingeschleustes <img src=x>
        self.assertFalse([1 for t, k, v in z.attrs if t == "img" and v == "x"])

    def test_export_schreibt_alles_und_kopiert_nur_benutzte_medien(self):
        with tempfile.TemporaryDirectory() as t:
            proj, ziel = Path(t) / "projekt", Path(t) / "web"
            (proj / "medien").mkdir(parents=True)
            (proj / "medien" / "a.jpg").write_bytes(b"JPG")
            (proj / "medien" / "unbenutzt.jpg").write_bytes(b"X")
            p = modell.beispiel_projekt()
            p.basis_url = "https://beispiel.de"
            p.seiten[0].bloecke.append(Block("bild", {"datei": "a.jpg", "alt": "Beschreibung", "unterschrift": "", "breite": "voll"}))
            geschrieben = erzeugen.exportieren(p, proj, ziel)
            for rel in ("index.html", "kontakt/index.html", "impressum/index.html", "datenschutz/index.html", "style.css", "404.html", "robots.txt", "sitemap.xml", "medien/a.jpg"):
                self.assertTrue((ziel / rel).is_file(), rel)
                self.assertIn(rel, geschrieben)
            self.assertFalse((ziel / "medien" / "unbenutzt.jpg").exists())
            self.assertIn("<loc>https://beispiel.de/kontakt/</loc>", (ziel / "sitemap.xml").read_text())
            self.assertIn("Sitemap: https://beispiel.de/sitemap.xml", (ziel / "robots.txt").read_text())
            unterseite = (ziel / "kontakt/index.html").read_text()
            self.assertIn('href="../style.css"', unterseite)
            self.assertIn('href="../index.html"', unterseite)
            self.assertIn('rel="canonical" href="https://beispiel.de/kontakt/"', unterseite)
            start = (ziel / "index.html").read_text()
            self.assertIn('href="style.css"', start)
            self.assertIn('src="medien/a.jpg"', start)
            self.assertIn('href="kontakt/"', start)                                 # Knopf im Titelbereich
            z = ziel.parent / "web.zip"
            erzeugen.als_zip(ziel, z)
            self.assertIn("kontakt/index.html", zipfile.ZipFile(z).namelist())

    def test_nur_gewuenschte_seiten_in_der_navigation(self):
        p = modell.beispiel_projekt()
        h = erzeugen.seite_html(p, p.seiten[0])
        nav = h[h.index("<nav"):h.index("</nav>")]
        self.assertIn("Kontakt", nav)
        self.assertNotIn("Impressum", nav)
        self.assertIn("Impressum", h[h.index('class="fuss"'):])

    def test_dateinamen_mit_pfadtricks_bleiben_im_medienordner(self):
        self.assertEqual(erzeugen.medium("../../etc/passwd", 0), "medien/passwd")
        self.assertEqual(erzeugen.medium("ein bild.jpg", 1), "../medien/ein%20bild.jpg")

    def test_kein_externes_in_der_seite(self):
        h = erzeugen.seite_html(modell.beispiel_projekt(), modell.beispiel_projekt().seiten[0]) + erzeugen.css(modell.beispiel_projekt())
        self.assertNotIn("<script", h)
        self.assertNotRegex(h, r"(src|href)=\"https?://")
        self.assertNotIn("@import", h)


class Pruefen(unittest.TestCase):
    def test_hinweise(self):
        with tempfile.TemporaryDirectory() as t:
            p = Projekt(seiten=[Seite("A", "a", "", True, [Block("bild", {"datei": "weg.jpg", "alt": ""}), Block("html", {"code": "<p>x</p>"})])])
            h = "\n".join(erzeugen.pruefen(p, Path(t)))
            for teil in ("keine Startseite", "Impressum", "Datenschutz", "keine Beschreibung", "keine Bildbeschreibung", "eigenen HTML-Code", "fehlt im Ordner"):
                self.assertIn(teil, h)

    def test_beispiel_hat_nur_die_erwarteten_hinweise(self):
        with tempfile.TemporaryDirectory() as t:
            h = erzeugen.pruefen(modell.beispiel_projekt(), Path(t))
            self.assertFalse([x for x in h if "Impressum" in x or "Datenschutz" in x or "Startseite" in x])


if __name__ == "__main__":
    unittest.main()
