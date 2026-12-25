import os
import sys
import tempfile
import unittest
from pathlib import Path

os.environ["QT_QPA_PLATFORM"] = "offscreen"
os.environ["VDSEITE_KEIN_UPDATE"] = "1"
os.environ["VDSEITE_OHNE_VORSCHAU"] = "1"
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from PyQt6.QtWidgets import QApplication, QFormLayout, QLineEdit, QPlainTextEdit  # noqa: E402

from vdseite import modell, oberflaeche  # noqa: E402

app = QApplication.instance() or QApplication([])


class Fenster(unittest.TestCase):
    def setUp(self):
        self.t = tempfile.TemporaryDirectory()
        self.o = Path(self.t.name) / "projekt"
        self.o.mkdir()
        self.w = oberflaeche.Hauptfenster()
        self.w.ordner = self.o

    def tearDown(self):
        self.w.timer.stop()
        self.w.geaendert = False
        self.w.close()
        self.t.cleanup()

    def felder(self):
        lay = self.w.felder_layout
        gefunden = []
        for i in range(lay.rowCount()):
            item = lay.itemAt(i, QFormLayout.ItemRole.FieldRole) or lay.itemAt(i, QFormLayout.ItemRole.SpanningRole)
            if item is not None and item.widget() is not None:
                gefunden.append(item.widget())
        return gefunden

    def test_startzustand(self):
        self.assertEqual(self.w.seitenliste.count(), 4)
        self.assertEqual(self.w.bausteine.count(), 4)
        self.assertTrue(self.felder())

    def test_text_im_feld_aendert_das_modell_und_die_liste(self):
        self.w.bausteine.setCurrentRow(0)                                  # Titelbereich
        titel = [f for f in self.felder() if isinstance(f, QLineEdit)][0]
        titel.setText("Neuer Titel")
        titel.textEdited.emit("Neuer Titel")
        self.assertEqual(self.w.projekt.seiten[0].bloecke[0].werte["titel"], "Neuer Titel")
        self.assertIn("Neuer Titel", self.w.bausteine.item(0).text())
        self.assertTrue(self.w.geaendert)
        self.assertTrue(self.w.windowTitle().startswith("* "))

    def test_mehrzeiliges_feld(self):
        self.w.bausteine.setCurrentRow(2)                                  # Text
        feld = [f for f in self.felder() if isinstance(f, QPlainTextEdit)][0]
        feld.setPlainText("Absatz eins\n\nAbsatz zwei")
        self.assertEqual(self.w.projekt.seiten[0].bloecke[2].werte["text"], "Absatz eins\n\nAbsatz zwei")

    def test_bausteine_hinzufuegen_schieben_kopieren_loeschen(self):
        s = self.w.projekt.seiten[0]
        n = len(s.bloecke)
        self.w.bausteine.setCurrentRow(0)
        self.w.baustein_neu("trenner")
        self.assertEqual((len(s.bloecke), s.bloecke[1].art, self.w.baustein_nr), (n + 1, "trenner", 1))
        self.w.baustein_schieben(1)
        self.assertEqual(s.bloecke[2].art, "trenner")
        self.w.baustein_kopieren()
        self.assertEqual([b.art for b in s.bloecke].count("trenner"), 2)
        self.w.baustein_loeschen()
        self.w.baustein_loeschen()
        self.assertEqual(len(s.bloecke), n)

    def test_seiten_neu_umbenennen_schieben(self):
        self.w.seite_neu()
        self.assertEqual(self.w.seitenliste.count(), 5)
        self.w.s_titel.setText("Über uns")
        self.w.s_titel.textEdited.emit("Über uns")
        self.w.s_slug.setText("")
        self.w.s_slug.textEdited.emit("")
        self.assertEqual(self.w.projekt.seiten[4].slug, "ueber-uns")
        self.w.seite_schieben(-1)
        self.assertEqual(self.w.projekt.seiten[3].titel, "Über uns")
        self.w.s_nav.setChecked(False)
        self.assertFalse(self.w.projekt.seiten[3].navigation)

    def test_bild_ablegen_ohne_ueberschreiben(self):
        q = Path(self.t.name) / "Mein Foto.JPG"
        q.write_bytes(b"AAA")
        self.assertEqual(oberflaeche.medium_ablegen(self.o, q), "mein-foto.jpg")
        self.assertEqual(oberflaeche.medium_ablegen(self.o, q), "mein-foto.jpg")        # gleiche Datei: nicht doppelt
        q.write_bytes(b"BBBB")
        self.assertEqual(oberflaeche.medium_ablegen(self.o, q), "mein-foto-1.jpg")        # andere Datei, gleicher Name: neuer Name
        self.assertEqual((self.o / "medien" / "mein-foto.jpg").read_bytes(), b"AAA")

    def test_speichern_und_oeffnen(self):
        self.w.projekt.name = "Testseite"
        self.assertTrue(self.w.speichern())
        self.assertTrue((self.o / "seite.vdseite").is_file())
        w2 = oberflaeche.Hauptfenster(self.o)
        self.assertEqual(w2.projekt.name, "Testseite")
        w2.timer.stop()
        w2.close()

    def test_vorschau_schreibt_die_seite(self):
        self.w.vorschau_aktualisieren()
        self.assertTrue((self.w.vorschau_ordner / "index.html").is_file())
        self.assertTrue((self.w.vorschau_ordner / "kontakt/index.html").is_file())

    def test_letzte_seite_bleibt(self):
        self.w.projekt.seiten = self.w.projekt.seiten[:1]
        self.w.alles_zeigen()
        self.w.seite_loeschen()
        self.assertEqual(len(self.w.projekt.seiten), 1)

    def test_jeder_baustein_zeigt_felder_ohne_fehler(self):
        for art in modell.BAUSTEINE:
            self.w.baustein_neu(art)
            self.assertEqual(self.w.baustein().art, art)
            self.felder()

    def test_rendert(self):
        self.w.show()
        bild = self.w.grab()
        self.assertFalse(bild.isNull())
        if os.environ.get("VDSEITE_BILD"):
            bild.save(os.environ["VDSEITE_BILD"])


if __name__ == "__main__":
    unittest.main()
