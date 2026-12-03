#!/usr/bin/env bash
# Compile the preprint with tectonic (or pdflatex + bibtex) and render PNG page previews.
#
# Output: paper/mnemona_preprint.pdf, build/mnemona_preprint.pdf, build/pages/page-*.png, build/latex_report.txt
set -euo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
PAPER="$HERE/paper"
BUILD="$HERE/build"
mkdir -p "$BUILD/pages"
rm -f "$BUILD"/pages/page-*.png

command -v pdftoppm >/dev/null || { echo "missing pdftoppm" >&2; exit 2; }

cd "$PAPER"
if command -v tectonic >/dev/null; then
  TECTONIC="$(command -v tectonic)"
elif [ -x "$HOME/.local/bin/tectonic" ]; then
  TECTONIC="$HOME/.local/bin/tectonic"
else
  TECTONIC=""
fi

if [ -n "$TECTONIC" ]; then
  "$TECTONIC" mnemona_preprint.tex > "$BUILD/tectonic.log" 2>&1
  cp mnemona_preprint.pdf "$BUILD/"
  pdftoppm -png -r 150 "$BUILD/mnemona_preprint.pdf" "$BUILD/pages/page"
  {
    echo "engine: tectonic"
    echo "pages: $(ls "$BUILD"/pages/page-*.png | wc -l)"
    echo "undefined refs/cites:"
    grep -iE "undefined|Citation .* undefined|Reference .* undefined" "$BUILD/tectonic.log" || echo "  none"
    echo "overfull boxes: $(grep -c 'Overfull' "$BUILD/tectonic.log" || true)"
    grep -A1 'Overfull' "$BUILD/tectonic.log" | head -40 || true
  } > "$BUILD/latex_report.txt"
  cat "$BUILD/latex_report.txt"
  echo "done: $PAPER/mnemona_preprint.pdf and $BUILD/mnemona_preprint.pdf"
  exit 0
fi

for tool in pdflatex bibtex; do
  command -v "$tool" >/dev/null || { echo "missing $tool (and tectonic not found)" >&2; exit 2; }
done

pdflatex -interaction=nonstopmode -halt-on-error mnemona_preprint.tex > "$BUILD/pass1.log"
bibtex mnemona_preprint > "$BUILD/bibtex.log" || { cat "$BUILD/bibtex.log"; exit 3; }
pdflatex -interaction=nonstopmode -halt-on-error mnemona_preprint.tex > "$BUILD/pass2.log"
pdflatex -interaction=nonstopmode -halt-on-error mnemona_preprint.tex > "$BUILD/pass3.log"

cp mnemona_preprint.pdf "$BUILD/"
cp mnemona_preprint.log "$BUILD/"
pdftoppm -png -r 150 "$BUILD/mnemona_preprint.pdf" "$BUILD/pages/page"

{
  echo "engine: pdflatex"
  echo "pages: $(ls "$BUILD"/pages/page-*.png | wc -l)"
  echo "undefined refs/cites:"
  grep -E "undefined|Citation .* undefined|Reference .* undefined" mnemona_preprint.log || echo "  none"
  echo "overfull boxes: $(grep -c '^Overfull' mnemona_preprint.log || true)"
  grep -A1 '^Overfull' mnemona_preprint.log | head -40 || true
  echo "bibtex warnings:"
  grep -i warning "$BUILD/bibtex.log" || echo "  none"
} > "$BUILD/latex_report.txt"
cat "$BUILD/latex_report.txt"

rm -f mnemona_preprint.aux mnemona_preprint.bbl mnemona_preprint.blg mnemona_preprint.out mnemona_preprint.log
echo "done: $PAPER/mnemona_preprint.pdf and $BUILD/mnemona_preprint.pdf"
