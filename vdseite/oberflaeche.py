"""Editor des Baukastens: Seiten links, Bausteine und ihre Felder in der Mitte, Live-Vorschau rechts."""
import os
import shutil
import sys
import tempfile
import webbrowser
from pathlib import Path

from PyQt6.QtCore import QSize, Qt, QTimer, QUrl
from PyQt6.QtGui import QAction, QColor, QIcon, QKeySequence
from PyQt6.QtWidgets import (QApplication, QCheckBox, QColorDialog, QComboBox, QDialog, QDialogButtonBox, QFileDialog, QFormLayout, QHBoxLayout, QLabel,
                             QLineEdit, QListWidget, QListWidgetItem, QMainWindow, QMenu, QMessageBox, QPlainTextEdit, QPushButton, QScrollArea, QSplitter,
                             QVBoxLayout, QWidget)

from . import VERSION, erzeugen, farben as f, modell, update_ui
from .modell import BAUSTEINE, THEMEN, Block, Projekt, Seite

try:
    if os.environ.get("VDSEITE_OHNE_VORSCHAU"):          # Notschalter: ohne Fenstervorschau (z. B. wenn QtWebEngine auf dem Rechner abstürzt)
        raise ImportError
    from PyQt6.QtWebEngineWidgets import QWebEngineView
except ImportError:                      # ohne Webengine: Vorschau im Browser
    QWebEngineView = None

STIL = f"""
QWidget {{ background: {f.BG}; color: {f.TEXT}; font-size: 13px; }}
QPushButton {{ background: {f.KOPF}; border: 1px solid {f.RAND}; border-radius: 8px; padding: 6px 12px; }}
QPushButton:hover {{ border-color: {f.BLAU}; }}
QPushButton#haupt {{ background: {f.BLAU}; border-color: {f.BLAU}; color: white; font-weight: bold; }}
QLineEdit, QComboBox, QPlainTextEdit {{ background: {f.KOPF}; border: 1px solid {f.RAND}; border-radius: 6px; padding: 5px; }}
QListWidget {{ background: {f.KACHEL}; border: 1px solid {f.RAND}; border-radius: 10px; outline: 0; }}
QListWidget::item {{ padding: 7px; border-radius: 6px; }} QListWidget::item:selected {{ background: {f.BLAU}; color: white; }}
QLabel#grau {{ color: {f.GEDAEMPFT}; }} QLabel#kopf {{ font-size: 15px; font-weight: bold; }}
QMenu {{ background: {f.KOPF}; border: 1px solid {f.RAND}; }} QMenu::item {{ padding: 6px 22px; }} QMenu::item:selected {{ background: {f.BLAU}; }}
QToolBar {{ background: {f.KOPF}; border: 0; spacing: 6px; padding: 4px; }}
QCheckBox::indicator {{ width: 16px; height: 16px; border: 1px solid {f.GEDAEMPFT}; border-radius: 4px; background: {f.KOPF}; }}
QCheckBox::indicator:checked {{ background: {f.ORANGE}; border-color: {f.ORANGE}; }}
"""
BILDER = "Bilder (*.png *.jpg *.jpeg *.gif *.webp *.svg *.avif)"


def kurz(b: Block) -> str:
    for schluessel, kind, _, _ in BAUSTEINE[b.art]["felder"]:
        if kind in ("text", "mehr") and b.wert(schluessel).strip():
            t = b.wert(schluessel).strip().replace("\n", " ")
            return t[:48] + ("…" if len(t) > 48 else "")
    for schluessel, kind, _, _ in BAUSTEINE[b.art]["felder"]:
        if kind == "bild" and b.wert(schluessel):
            return b.wert(schluessel)
    return ""


def medium_ablegen(projektordner: Path, quelle: Path) -> str:
    """Eine Bilddatei in `medien/` des Projekts kopieren (ohne etwas zu überschreiben) und den Namen zurückgeben."""
    ziel_ordner = projektordner / "medien"
    ziel_ordner.mkdir(parents=True, exist_ok=True)
    name = modell.slug_aus(quelle.stem) + quelle.suffix.lower()
    ziel, n = ziel_ordner / name, 1
    while ziel.exists():
        if ziel.stat().st_size == quelle.stat().st_size and ziel.read_bytes() == quelle.read_bytes():
            return ziel.name                                   # dieselbe Datei liegt schon da
        ziel = ziel_ordner / f"{Path(name).stem}-{n}{Path(name).suffix}"
        n += 1
    shutil.copy2(quelle, ziel)
    return ziel.name


class Einstellungen(QDialog):
    def __init__(self, eltern, p: Projekt):
        super().__init__(eltern)
        self.setWindowTitle("Seiteneinstellungen")
        self.akzent = p.akzent
        form = QFormLayout(self)
        self.name = QLineEdit(p.name)
        self.thema = QComboBox()
        self.thema.addItems(THEMEN)
        self.thema.setCurrentText(p.thema)
        self.farbe = QPushButton(p.akzent)
        self.farbe.clicked.connect(self._farbe)
        self._farbe_zeigen()
        self.schrift = QComboBox()
        self.schrift.addItems(("sans", "serif"))
        self.schrift.setCurrentText(p.schrift)
        self.basis = QLineEdit(p.basis_url)
        self.basis.setPlaceholderText("https://beispiel.de (für Sitemap und Suchmaschinen)")
        self.fuss = QLineEdit(p.fusszeile)
        self.sprache = QLineEdit(p.sprache)
        for text, w in (("Name der Seite", self.name), ("Thema", self.thema), ("Akzentfarbe", self.farbe), ("Schrift", self.schrift),
                        ("Adresse der Seite", self.basis), ("Fußzeile", self.fuss), ("Sprache (de, en …)", self.sprache)):
            form.addRow(text, w)
        k = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        k.accepted.connect(self.accept)
        k.rejected.connect(self.reject)
        form.addRow(k)

    def _farbe_zeigen(self):
        self.farbe.setText(self.akzent)
        self.farbe.setStyleSheet(f"background: {self.akzent}; color: {erzeugen.hell_oder_dunkel(self.akzent)}; border: 1px solid {f.RAND}; border-radius: 8px; padding: 6px;")

    def _farbe(self):
        c = QColorDialog.getColor(QColor(self.akzent), self, "Akzentfarbe")
        if c.isValid():
            self.akzent = c.name()
            self._farbe_zeigen()

    def uebernehmen(self, p: Projekt):
        p.name, p.thema, p.akzent, p.schrift = self.name.text().strip() or p.name, self.thema.currentText(), self.akzent, self.schrift.currentText()
        p.basis_url, p.fusszeile, p.sprache = self.basis.text().strip().rstrip("/"), self.fuss.text(), self.sprache.text().strip() or "de"


class Hauptfenster(QMainWindow):
    def __init__(self, ordner: Path | None = None):
        super().__init__()
        self.setStyleSheet(STIL)
        self.resize(1500, 880)
        self.projekt = modell.beispiel_projekt()
        self.ordner: Path | None = None
        self.geaendert = False
        self.seite_nr = 0
        self.baustein_nr = -1
        self.ladend = False
        self.vorschau_ordner = Path(tempfile.mkdtemp(prefix="vdseite-vorschau-"))
        self.timer = QTimer(self)
        self.timer.setSingleShot(True)
        self.timer.setInterval(350)
        self.timer.timeout.connect(self.vorschau_aktualisieren)

        teiler = QSplitter()
        self.setCentralWidget(teiler)
        # links: Seiten
        links = QWidget()
        ll = QVBoxLayout(links)
        ll.addWidget(self._kopf("Seiten"))
        self.seitenliste = QListWidget()
        self.seitenliste.currentRowChanged.connect(self.seite_waehlen)
        ll.addWidget(self.seitenliste, 1)
        reihe = QHBoxLayout()
        for text, fn in (("＋", self.seite_neu), ("↑", lambda: self.seite_schieben(-1)), ("↓", lambda: self.seite_schieben(1)), ("Löschen", self.seite_loeschen)):
            b = QPushButton(text)
            b.clicked.connect(fn)
            reihe.addWidget(b)
        ll.addLayout(reihe)
        form = QFormLayout()
        self.s_titel, self.s_slug, self.s_beschr = QLineEdit(), QLineEdit(), QLineEdit()
        self.s_nav = QCheckBox("Im Menü zeigen")
        self.s_beschr.setPlaceholderText("Beschreibung für Suchmaschinen")
        for w in (self.s_titel, self.s_slug, self.s_beschr):
            w.textEdited.connect(self.seite_geaendert)
        self.s_nav.toggled.connect(self.seite_geaendert)
        form.addRow("Titel", self.s_titel)
        form.addRow("Adresse", self.s_slug)
        form.addRow("Text", self.s_beschr)
        form.addRow(self.s_nav)
        ll.addLayout(form)
        teiler.addWidget(links)
        # Mitte: Bausteine + Felder
        mitte = QWidget()
        ml = QVBoxLayout(mitte)
        ml.addWidget(self._kopf("Bausteine"))
        self.bausteine = QListWidget()
        self.bausteine.currentRowChanged.connect(self.baustein_waehlen)
        ml.addWidget(self.bausteine, 2)
        reihe = QHBoxLayout()
        self.neu_knopf = QPushButton("＋ Baustein hinzufügen")
        self.neu_knopf.setObjectName("haupt")
        menue = QMenu(self.neu_knopf)
        for art, d in BAUSTEINE.items():
            menue.addAction(d["name"]).triggered.connect(lambda _=False, art=art: self.baustein_neu(art))
        self.neu_knopf.setMenu(menue)
        reihe.addWidget(self.neu_knopf, 1)
        for text, fn in (("↑", lambda: self.baustein_schieben(-1)), ("↓", lambda: self.baustein_schieben(1)), ("Kopie", self.baustein_kopieren), ("Löschen", self.baustein_loeschen)):
            b = QPushButton(text)
            b.clicked.connect(fn)
            reihe.addWidget(b)
        ml.addLayout(reihe)
        self.felder_titel = self._kopf("Einstellungen des Bausteins")
        ml.addWidget(self.felder_titel)
        rolle = QScrollArea()
        rolle.setWidgetResizable(True)
        self.felder_widget = QWidget()
        self.felder_layout = QFormLayout(self.felder_widget)
        rolle.setWidget(self.felder_widget)
        ml.addWidget(rolle, 3)
        teiler.addWidget(mitte)
        # rechts: Vorschau
        rechts = QWidget()
        rl = QVBoxLayout(rechts)
        rl.addWidget(self._kopf("Vorschau"))
        if QWebEngineView is not None:
            self.ansicht = QWebEngineView()
            rl.addWidget(self.ansicht, 1)
        else:
            self.ansicht = None
            hinweis = QLabel("Keine Vorschau im Fenster (QtWebEngine fehlt). „Im Browser ansehen“ geht trotzdem.")
            hinweis.setObjectName("grau")
            hinweis.setWordWrap(True)
            rl.addWidget(hinweis, 1)
        teiler.addWidget(rechts)
        teiler.setSizes([300, 480, 720])

        self._menue()
        self.statusBar().showMessage("Neues Projekt – speichere es in einem eigenen Ordner.")
        self.alles_zeigen()
        if ordner:
            self.oeffnen_aus(ordner)
        if not os.environ.get("VDSEITE_KEIN_UPDATE"):
            QTimer.singleShot(9000, lambda: update_ui.suchen(self))

    def hinweis(self, text: str):            # für das Selbst-Update
        self.statusBar().showMessage(text)

    # ---- Aufbau ----
    def _kopf(self, text: str) -> QLabel:
        l = QLabel(text)
        l.setObjectName("kopf")
        return l

    def _menue(self):
        leiste = self.addToolBar("Haupt")
        leiste.setMovable(False)
        for text, kurzbefehl, fn in (("Neu", "Ctrl+N", self.neu), ("Öffnen …", "Ctrl+O", self.oeffnen), ("Speichern", "Ctrl+S", self.speichern),
                                     ("Seiteneinstellungen …", "", self.einstellungen), ("Prüfen", "", self.pruefen),
                                     ("Exportieren …", "Ctrl+E", self.exportieren), ("Als ZIP …", "", self.zip_exportieren), ("Im Browser ansehen", "F5", self.im_browser)):
            a = QAction(text, self)
            if kurzbefehl:
                a.setShortcut(QKeySequence(kurzbefehl))
            a.triggered.connect(lambda _=False, fn=fn: fn())
            leiste.addAction(a)

    # ---- Anzeigen ----
    def seite(self) -> Seite | None:
        return self.projekt.seiten[self.seite_nr] if 0 <= self.seite_nr < len(self.projekt.seiten) else None

    def baustein(self) -> Block | None:
        s = self.seite()
        return s.bloecke[self.baustein_nr] if s and 0 <= self.baustein_nr < len(s.bloecke) else None

    def alles_zeigen(self):
        self.ladend = True
        self.seitenliste.clear()
        for s in self.projekt.seiten:
            self.seitenliste.addItem(QListWidgetItem(s.titel + ("" if s.navigation else "  (nicht im Menü)")))
        self.seite_nr = min(self.seite_nr, len(self.projekt.seiten) - 1)
        self.seitenliste.setCurrentRow(self.seite_nr)
        self.ladend = False
        self.seite_zeigen()

    def seite_zeigen(self):
        s = self.seite()
        self.ladend = True
        for w in (self.s_titel, self.s_slug, self.s_beschr, self.s_nav):
            w.setEnabled(s is not None)
        if s:
            self.s_titel.setText(s.titel)
            self.s_slug.setText(s.slug)
            self.s_beschr.setText(s.beschreibung)
            self.s_nav.setChecked(s.navigation)
        self.bausteine.clear()
        for b in (s.bloecke if s else []):
            self.bausteine.addItem(QListWidgetItem(f"{BAUSTEINE[b.art]['name']}  ·  {kurz(b)}" if kurz(b) else BAUSTEINE[b.art]["name"]))
        self.baustein_nr = min(self.baustein_nr, len(s.bloecke) - 1) if s else -1
        if self.baustein_nr < 0 and s and s.bloecke:
            self.baustein_nr = 0
        self.bausteine.setCurrentRow(self.baustein_nr)
        self.ladend = False
        self.felder_zeigen()
        self.aenderung(vorschau=True, markieren=False)

    def felder_zeigen(self):
        while self.felder_layout.rowCount():
            self.felder_layout.removeRow(0)
        b = self.baustein()
        self.felder_titel.setText(f"Einstellungen: {BAUSTEINE[b.art]['name']}" if b else "Einstellungen des Bausteins")
        if not b:
            return
        if not BAUSTEINE[b.art]["felder"]:
            hinweis = QLabel("Dieser Baustein hat nichts einzustellen.")
            hinweis.setObjectName("grau")
            self.felder_layout.addRow(hinweis)
        for schluessel, kind, text, auswahl in BAUSTEINE[b.art]["felder"]:
            wert = b.wert(schluessel)
            if kind == "text":
                w = QLineEdit(wert)
                w.textEdited.connect(lambda t, k=schluessel: self.wert_setzen(k, t))
            elif kind == "mehr":
                w = QPlainTextEdit(wert)
                w.setMinimumHeight(90 if schluessel != "code" else 200)
                if schluessel != "code":
                    w.setMaximumHeight(150)
                w.textChanged.connect(lambda k=schluessel, w=w: self.wert_setzen(k, w.toPlainText()))
            elif kind == "auswahl":
                w = QComboBox()
                w.addItems(auswahl)
                w.setCurrentText(wert if wert in auswahl else auswahl[0])
                w.currentTextChanged.connect(lambda t, k=schluessel: self.wert_setzen(k, t))
            elif kind == "bild":
                w = QWidget()
                h = QHBoxLayout(w)
                h.setContentsMargins(0, 0, 0, 0)
                zeile = QLineEdit(wert)
                zeile.setReadOnly(True)
                wahl = QPushButton("Wählen …")
                weg = QPushButton("✕")
                weg.setFixedWidth(34)
                wahl.clicked.connect(lambda _=False, k=schluessel, z=zeile: self.bild_waehlen(k, z))
                weg.clicked.connect(lambda _=False, k=schluessel, z=zeile: (z.setText(""), self.wert_setzen(k, "")))
                for x in (zeile, wahl, weg):
                    h.addWidget(x)
            elif kind == "bilder":
                w = QWidget()
                v = QVBoxLayout(w)
                v.setContentsMargins(0, 0, 0, 0)
                feld = QPlainTextEdit(wert)
                feld.setMinimumHeight(120)
                feld.textChanged.connect(lambda k=schluessel, fl=feld: self.wert_setzen(k, fl.toPlainText()))
                mehr = QPushButton("Bilder hinzufügen …")
                mehr.clicked.connect(lambda _=False, fl=feld: self.bilder_hinzufuegen(fl))
                v.addWidget(feld)
                v.addWidget(mehr)
            else:
                continue
            beschriftung = QLabel(text)
            beschriftung.setWordWrap(True)
            self.felder_layout.addRow(beschriftung, w)

    # ---- Ändern ----
    def aenderung(self, vorschau: bool = True, markieren: bool = True):
        if markieren:
            self.geaendert = True
        self.setWindowTitle(f"{'* ' if self.geaendert else ''}{self.projekt.name} – Visual Death Seite {VERSION}")
        if vorschau:
            self.timer.start()

    def wert_setzen(self, schluessel: str, wert: str):
        b = self.baustein()
        if b is not None and not self.ladend:
            b.werte[schluessel] = wert
            item = self.bausteine.item(self.baustein_nr)
            if item:
                item.setText(f"{BAUSTEINE[b.art]['name']}  ·  {kurz(b)}" if kurz(b) else BAUSTEINE[b.art]["name"])
            self.aenderung()

    def seite_geaendert(self, *_):
        s = self.seite()
        if s is None or self.ladend:
            return
        s.titel, s.beschreibung, s.navigation = self.s_titel.text(), self.s_beschr.text(), self.s_nav.isChecked()
        slug = modell.slug_aus(self.s_slug.text()) if self.s_slug.text().strip() else modell.slug_aus(s.titel)
        s.slug = slug
        self.seitenliste.item(self.seite_nr).setText(s.titel + ("" if s.navigation else "  (nicht im Menü)"))
        self.aenderung()

    def seite_waehlen(self, nr: int):
        if self.ladend or nr < 0:
            return
        self.seite_nr, self.baustein_nr = nr, 0
        self.seite_zeigen()

    def baustein_waehlen(self, nr: int):
        if self.ladend:
            return
        self.baustein_nr = nr
        self.felder_zeigen()

    def seite_neu(self):
        titel = f"Seite {len(self.projekt.seiten) + 1}"
        self.projekt.seiten.append(Seite(titel, "", "", True, [Block("ueberschrift", {"text": titel, "stufe": "2"}), modell.block_neu("text")]))
        self.seite_nr, self.baustein_nr = len(self.projekt.seiten) - 1, 0
        self.alles_zeigen()
        self.aenderung()

    def seite_loeschen(self):
        s = self.seite()
        if s is None or len(self.projekt.seiten) <= 1:
            return self.statusBar().showMessage("Die letzte Seite bleibt.")
        if QMessageBox.question(self, "Seite löschen", f"Seite „{s.titel}“ mit allen Bausteinen löschen?") != QMessageBox.StandardButton.Yes:
            return
        del self.projekt.seiten[self.seite_nr]
        self.alles_zeigen()
        self.aenderung()

    def seite_schieben(self, r: int):
        n = self.seite_nr + r
        if 0 <= n < len(self.projekt.seiten):
            l = self.projekt.seiten
            l[self.seite_nr], l[n] = l[n], l[self.seite_nr]
            self.seite_nr = n
            self.alles_zeigen()
            self.aenderung()

    def baustein_neu(self, art: str):
        s = self.seite()
        if s is None:
            return
        pos = self.baustein_nr + 1 if self.baustein_nr >= 0 else len(s.bloecke)
        s.bloecke.insert(pos, modell.block_neu(art))
        self.baustein_nr = pos
        self.seite_zeigen()
        self.aenderung()

    def baustein_loeschen(self):
        s, b = self.seite(), self.baustein()
        if s is None or b is None:
            return
        del s.bloecke[self.baustein_nr]
        self.seite_zeigen()
        self.aenderung()

    def baustein_kopieren(self):
        s, b = self.seite(), self.baustein()
        if s is None or b is None:
            return
        s.bloecke.insert(self.baustein_nr + 1, Block(b.art, dict(b.werte)))
        self.baustein_nr += 1
        self.seite_zeigen()
        self.aenderung()

    def baustein_schieben(self, r: int):
        s = self.seite()
        n = self.baustein_nr + r
        if s and 0 <= self.baustein_nr < len(s.bloecke) and 0 <= n < len(s.bloecke):
            s.bloecke[self.baustein_nr], s.bloecke[n] = s.bloecke[n], s.bloecke[self.baustein_nr]
            self.baustein_nr = n
            self.seite_zeigen()
            self.aenderung()

    # ---- Bilder ----
    def _ordner_noetig(self) -> Path | None:
        if self.ordner is None and not self.speichern():
            return None
        return self.ordner

    def bild_waehlen(self, schluessel: str, zeile: QLineEdit):
        ordner = self._ordner_noetig()
        if ordner is None:
            return
        pfad = QFileDialog.getOpenFileName(self, "Bild wählen", str(Path.home() / "Bilder"), BILDER)[0]
        if pfad:
            name = medium_ablegen(ordner, Path(pfad))
            zeile.setText(name)
            self.wert_setzen(schluessel, name)

    def bilder_hinzufuegen(self, feld: QPlainTextEdit):
        ordner = self._ordner_noetig()
        if ordner is None:
            return
        pfade = QFileDialog.getOpenFileNames(self, "Bilder wählen", str(Path.home() / "Bilder"), BILDER)[0]
        zeilen = [feld.toPlainText().rstrip()] if feld.toPlainText().strip() else []
        zeilen += [f"{medium_ablegen(ordner, Path(p))} | " for p in pfade]
        feld.setPlainText("\n".join(zeilen))

    # ---- Datei ----
    def neu(self):
        if not self._verwerfen_ok():
            return
        ordner = QFileDialog.getExistingDirectory(self, "Ordner für das neue Projekt (am besten ein leerer, neuer Ordner)", str(Path.home()))
        if not ordner:
            return
        self.projekt, self.ordner = modell.beispiel_projekt(), Path(ordner)
        self.seite_nr = self.baustein_nr = 0
        self.alles_zeigen()
        self.speichern()

    def oeffnen(self):
        if not self._verwerfen_ok():
            return
        ordner = QFileDialog.getExistingDirectory(self, "Projektordner öffnen (der Ordner mit seite.vdseite)", str(Path.home()))
        if ordner:
            self.oeffnen_aus(Path(ordner))

    def oeffnen_aus(self, ordner: Path):
        datei = ordner / "seite.vdseite" if ordner.is_dir() else ordner
        try:
            self.projekt = modell.laden(datei)
        except (OSError, ValueError, KeyError) as e:
            return QMessageBox.warning(self, "Öffnen", f"Das Projekt lässt sich nicht öffnen:\n{e}")
        self.ordner = datei.parent
        self.seite_nr = self.baustein_nr = 0
        self.geaendert = False
        self.alles_zeigen()
        self.statusBar().showMessage(f"Geöffnet: {self.ordner}")

    def speichern(self) -> bool:
        if self.ordner is None:
            ordner = QFileDialog.getExistingDirectory(self, "Projektordner wählen (hier liegen seite.vdseite und die Bilder)", str(Path.home()))
            if not ordner:
                return False
            self.ordner = Path(ordner)
        try:
            modell.speichern(self.projekt, self.ordner / "seite.vdseite")
        except OSError as e:
            QMessageBox.warning(self, "Speichern", str(e))
            return False
        self.geaendert = False
        self.aenderung(vorschau=False, markieren=False)
        self.statusBar().showMessage(f"Gespeichert: {self.ordner / 'seite.vdseite'}")
        return True

    def _verwerfen_ok(self) -> bool:
        if not self.geaendert:
            return True
        wahl = QMessageBox.question(self, "Ungespeicherte Änderungen", "Zuerst speichern?", QMessageBox.StandardButton.Save | QMessageBox.StandardButton.Discard | QMessageBox.StandardButton.Cancel)
        if wahl == QMessageBox.StandardButton.Save:
            return self.speichern()
        return wahl == QMessageBox.StandardButton.Discard

    def closeEvent(self, e):
        if self._verwerfen_ok():
            shutil.rmtree(self.vorschau_ordner, ignore_errors=True)
            e.accept()
        else:
            e.ignore()

    # ---- Vorschau und Export ----
    def vorschau_aktualisieren(self):
        s = self.seite()
        if s is None:
            return
        try:
            erzeugen.exportieren(self.projekt, self.ordner or Path(self.vorschau_ordner), self.vorschau_ordner)
        except OSError as e:
            return self.statusBar().showMessage(f"Vorschau nicht möglich: {e}")
        if self.ansicht is not None:
            rel = "index.html" if s.slug == "index" else f"{s.slug}/index.html"
            self.ansicht.load(QUrl.fromLocalFile(str(self.vorschau_ordner / rel)))

    def seitenpfad(self) -> Path:
        s = self.seite()
        return self.vorschau_ordner / ("index.html" if not s or s.slug == "index" else f"{s.slug}/index.html")

    def im_browser(self):
        self.vorschau_aktualisieren()
        webbrowser.open(self.seitenpfad().as_uri())

    def einstellungen(self):
        d = Einstellungen(self, self.projekt)
        if d.exec() == QDialog.DialogCode.Accepted:
            d.uebernehmen(self.projekt)
            self.aenderung()

    def pruefen(self):
        hinweise = erzeugen.pruefen(self.projekt, self.ordner or self.vorschau_ordner)
        QMessageBox.information(self, "Prüfen", "\n".join(f"• {h}" for h in hinweise) if hinweise else "Alles in Ordnung – keine Hinweise.")

    def exportieren(self) -> Path | None:
        if self.ordner is None and not self.speichern():
            return None
        ziel = QFileDialog.getExistingDirectory(self, "Zielordner für die fertige Seite", str(Path.home()))
        if not ziel:
            return None
        hinweise = erzeugen.pruefen(self.projekt, self.ordner)
        if hinweise and QMessageBox.question(self, "Hinweise", "Vor dem Exportieren:\n\n" + "\n".join(f"• {h}" for h in hinweise[:12]) + "\n\nTrotzdem exportieren?") != QMessageBox.StandardButton.Yes:
            return None
        erzeugen.exportieren(self.projekt, self.ordner, Path(ziel))
        self.statusBar().showMessage(f"Exportiert nach {ziel} – den Ordner auf einen beliebigen Webspace hochladen.")
        return Path(ziel)

    def zip_exportieren(self):
        if self.ordner is None and not self.speichern():
            return
        datei = QFileDialog.getSaveFileName(self, "ZIP speichern", str(Path.home() / f"{modell.slug_aus(self.projekt.name)}.zip"), "ZIP (*.zip)")[0]
        if not datei:
            return
        with tempfile.TemporaryDirectory() as t:
            erzeugen.exportieren(self.projekt, self.ordner, Path(t))
            erzeugen.als_zip(Path(t), Path(datei))
        self.statusBar().showMessage(f"ZIP gespeichert: {datei}")


def main(argv: list[str]) -> int:
    app = QApplication(argv)
    app.setApplicationName("visual-death-seite")
    app.setDesktopFileName("visual-death-seite")
    app.setStyleSheet(STIL)
    symbol = Path(__file__).parent / "assets" / "vdseite.svg"
    if symbol.exists():
        app.setWindowIcon(QIcon(str(symbol)))
    ordner = Path(argv[1]) if len(argv) > 1 and Path(argv[1]).exists() else None
    fenster = Hauptfenster(ordner)
    fenster.show()
    code = app.exec()
    if getattr(fenster, "neustart", False):
        os.execv(sys.executable, [sys.executable, "-m", "vdseite", *argv[1:]])
    return code
