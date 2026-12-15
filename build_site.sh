#!/usr/bin/env bash
# Builds the public web version into _site/ (deployed to GitHub Pages by CI).
# Uses only the public render, so no private values are needed or included.
set -euo pipefail
cd "$(dirname "$0")"
rm -rf _site && mkdir -p _site
python3 render.py --public > _site/index.html
cp JonoFinger_ResumePublic.pdf JonoFinger_ResumePublic.odt _site/
cp peer-feedback.html JonoFinger_PeerFeedback_Udemy2023.pdf _site/
# Guard: no private fields may survive the public render
if grep -q 'data-env=' _site/index.html; then
  echo "FAIL: _site/index.html still has private fields" >&2; exit 1
fi
echo "Built _site/"
