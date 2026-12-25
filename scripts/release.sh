#!/bin/sh
# Release bauen: sh scripts/release.sh 0.1.0 notizen.md
set -eu
cd "$(dirname "$0")/.."
V="$1"; NOTIZEN="$2"
grep -qx "VERSION = \"$V\"" vdseite/__init__.py || { echo "VERSION in vdseite/__init__.py ist nicht $V" >&2; exit 1; }
[ -z "$(git status --porcelain --untracked-files=no)" ] || { echo "Arbeitsverzeichnis ist nicht sauber" >&2; exit 1; }
QT_QPA_PLATFORM=offscreen "${PYTHON:-python3}" -W ignore -m unittest discover -s tests
D=$(mktemp -d); trap 'rm -rf "$D"' EXIT
git archive --format=tar.gz --prefix=VisualDeathSeite/ -o "$D/VisualDeathSeite-Linux.tar.gz" HEAD vdseite system install.sh visual-death-seite.desktop README.md LICENSE
(cd "$D" && sha256sum VisualDeathSeite-Linux.tar.gz > SHA256SUMS.txt)
git tag "v$V"
git push -q origin HEAD "v$V"
gh release create "v$V" --title "Visual Death Seite $V" --notes-file "$NOTIZEN" "$D/VisualDeathSeite-Linux.tar.gz" "$D/SHA256SUMS.txt"
sh "$HOME/Dev/visual-death/tools/versionen-veroeffentlichen.sh" || echo "Hinweis: Versionsliste nicht aktualisiert" >&2
