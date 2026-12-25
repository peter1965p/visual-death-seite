#!/bin/sh
# Installiert Visual Death Seite systemweit (als root).   sudo sh install.sh   |   sudo sh install.sh --entfernen
set -eu
[ "$(id -u)" -eq 0 ] || { echo "Bitte mit sudo starten." >&2; exit 1; }
HIER=$(cd "$(dirname "$0")" && pwd)
if [ "${1:-}" = "--entfernen" ]; then
  rm -rf /usr/lib/visual-death-seite /usr/bin/visual-death-seite /usr/share/applications/visual-death-seite.desktop /usr/share/icons/hicolor/scalable/apps/visual-death-seite.svg
  echo "Entfernt (deine Projekte bleiben)."; exit 0
fi
rm -rf /usr/lib/visual-death-seite/vdseite
install -d /usr/lib/visual-death-seite
cp -r "$HIER/vdseite" /usr/lib/visual-death-seite/
find /usr/lib/visual-death-seite -name __pycache__ -prune -exec rm -rf {} +
install -Dm755 "$HIER/system/visual-death-seite" /usr/bin/visual-death-seite
install -Dm644 "$HIER/visual-death-seite.desktop" /usr/share/applications/visual-death-seite.desktop
install -Dm644 "$HIER/vdseite/assets/vdseite.svg" /usr/share/icons/hicolor/scalable/apps/visual-death-seite.svg
gtk-update-icon-cache -q /usr/share/icons/hicolor 2>/dev/null || true
echo "Fertig. Starten: Visual Death Seite im Menü oder 'visual-death-seite'."
