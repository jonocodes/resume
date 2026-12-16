#!/usr/bin/env bash
# Builds the public web version into _site/ (deployed to GitHub Pages by CI).
# Uses only the public render, so no private values are needed or included.
set -euo pipefail
cd "$(dirname "$0")"
# The committed PDFs must be built from the current HTML (the site serves them as-is)
python3 pdfs.py check
rm -rf _site && mkdir -p _site
python3 render.py --public > _site/index.html
cp JonoFinger_ResumePublic.pdf JonoFinger_ResumePublic.odt _site/
cp peer-feedback.html JonoFinger_PeerFeedback_Udemy2023.pdf _site/
# Guard: no private fields may survive the public render
if grep -q 'data-env=' _site/index.html; then
  echo "FAIL: _site/index.html still has private fields" >&2; exit 1
fi
# Guard: the footer's last-updated date was stamped
if ! grep -qE '<time[^>]*datetime="[0-9]{4}-[0-9]{2}"' _site/index.html; then
  echo "FAIL: _site/index.html has no last-updated date" >&2; exit 1
fi
# Guard: every relative link in the published pages points at a published file
grep -ohE 'href="[^"#:/][^"#:]*"' _site/*.html | sed -E 's/^href="(.*)"$/\1/' | sort -u |
  while read -r f; do
    [ -e "_site/$f" ] || { echo "FAIL: dead relative link $f" >&2; exit 1; }
  done
echo "Built _site/"
