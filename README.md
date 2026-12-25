# Visual Death Seite

Der Webseiten-Baukasten für Visual Death OS: Seiten aus Bausteinen zusammenstellen, daneben die **Live-Vorschau**, am Ende eine **fertige statische Seite** (HTML + CSS), die auf jeden Webspace passt – ohne Server, ohne Datenbank, ohne Skripte.

- **Bausteine:** Titelbereich (mit Hintergrundbild und Knopf), Überschrift, Text (Absätze, **fett**, *kursiv*, Links), Bild (mit Beschreibung und Unterschrift), Spalten (2–3), Bildergalerie, Karten, Knopf, Kontakt, Trennlinie, eigener HTML-Code.
- **Vier Themen:** dunkel (Visual-Death-Look), hell, Magazin, schlicht – dazu eine **Akzentfarbe** und Schriftwahl (Sans/Serif). Alles responsiv, mit Sprunglink „Zum Inhalt“, sauberer Überschriftenstruktur und Druckansicht.
- **Seiten:** beliebig viele, Reihenfolge und Menü frei wählbar; Impressum und Datenschutz liegen als Vorlage bei und erscheinen automatisch in der Fußzeile.
- **Prüfen vor dem Veröffentlichen:** fehlende Bildbeschreibungen (Barrierefreiheit), fehlendes Impressum/Datenschutz, fehlende Dateien, zu große Bilder, Seiten ohne Beschreibung.
- **Export:** in einen Ordner oder als ZIP; mit der Adresse der Seite (Einstellungen) entstehen `sitemap.xml`, `robots.txt` und kanonische Adressen. Dazu `404.html`.
- **Datenschutz:** die erzeugte Seite lädt nichts von fremden Servern (keine Webschriften, keine Skripte, kein Tracking).

Das Impressum und die Datenschutzerklärung sind **Vorlagen mit Platzhaltertext** – ausfüllen musst du sie selbst (rechtliche Pflichtangaben); der Baukasten ersetzt keine Rechtsberatung.

## Ein Projekt

Jedes Projekt ist ein Ordner: `seite.vdseite` (lesbares JSON) und `medien/` mit den Bildern. Bilder, die du auswählst, werden in `medien/` kopiert. Den Ordner kannst du in PlexCloud oder mit Git sichern.

## Installieren

```
sudo sh install.sh               # oder das Paket „visualdeath-seite“ aus der Visual-Death-Paketquelle
```

Voraussetzungen: Python 3, PyQt6, PyQt6-WebEngine (Vorschau im Fenster). Stürzt QtWebEngine auf deinem Rechner ab, starte mit `VDSEITE_OHNE_VORSCHAU=1 visual-death-seite`; „Im Browser ansehen“ (F5) zeigt die Seite dann im normalen Browser.

## Tests

```
QT_QPA_PLATFORM=offscreen python3 -m unittest discover -s tests
```

Geprüft: Modell (Speichern, Laden, kaputte und neuere Dateien), alle Bausteine in allen Themen als wohlgeformtes HTML, Entschärfung von Eingaben (HTML, `javascript:`-Links, Pfadtricks in Dateinamen), Sitemap, ZIP, Seitentiefen bei Links, Editor (Felder, Bausteine, Seiten, Bilder, Speichern/Öffnen).

Lizenz: GPL-3.0-or-later.
