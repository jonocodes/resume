#!/usr/bin/env bash
# Builds the public resume (PDF + ODT) and, when RESUME_PHONE/RESUME_EMAIL are set,
# the private one too. Private values come only from the environment (see .env.example).
set -euo pipefail
cd "$(dirname "$0")"
CHROME="${CHROME:-google-chrome}"
FLAGS=(--headless=new --disable-gpu --no-pdf-header-footer ${CHROME_FLAGS:-})
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT

pdf() { # pdf <render flags...> <out.pdf>
  local out="${*: -1}"
  python3 render.py "${@:1:$#-1}" > "$tmp/resume.html"
  "$CHROME" "${FLAGS[@]}" --print-to-pdf="$out" "file://$tmp/resume.html"
}

pdf --public JonoFinger_ResumePublic.pdf
# Udemy 2023 peer feedback: a static page, no private fields
"$CHROME" "${FLAGS[@]}" --print-to-pdf=JonoFinger_PeerFeedback_Udemy2023.pdf "file://$PWD/peer-feedback.html"
python3 build_odt.py --public
# record the sources and month these PDFs were built from (checked by CI, see pdfs.py)
python3 pdfs.py stamp

if [[ -n "${RESUME_PHONE:-}" && -n "${RESUME_EMAIL:-}" ]]; then
  pdf JonoFinger_ResumePrivate.pdf
  python3 build_odt.py
else
  echo "Skipping private build: set RESUME_PHONE and RESUME_EMAIL (e.g. in .env)" >&2
fi
