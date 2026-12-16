# Loads RESUME_PHONE / RESUME_EMAIL from .env when present (see .env.example)
set dotenv-load

# List recipes
default:
    @just --list

# Build public PDF/ODT, plus private ones when the env vars are set
build:
    ./build.sh

# Remove generated files
clean:
    rm -f JonoFinger_ResumePrivate.pdf JonoFinger_ResumePrivate.odt JonoFinger_ResumePublic.pdf JonoFinger_ResumePublic.odt

# Verify private values stay out of the repo and the public builds
check:
    #!/usr/bin/env bash
    set -euo pipefail
    : "${RESUME_PHONE:?set RESUME_PHONE (e.g. in .env) so check knows what to look for}"
    : "${RESUME_EMAIL:?set RESUME_EMAIL (e.g. in .env) so check knows what to look for}"
    has() { grep -qF -e "$RESUME_PHONE" -e "$RESUME_EMAIL"; }
    fail=0
    for f in $(ls -A | grep -vE '^(\.env|\.flox|\.direnv|\.git|.*Private.*|.*\.(pdf|odt))$'); do
      if [ -f "$f" ] && has < "$f"; then echo "FAIL: $f contains a private value"; fail=1; fi
    done
    if pdftotext JonoFinger_ResumePublic.pdf - | has; then echo "FAIL: public PDF has private info"; fail=1; fi
    if unzip -p JonoFinger_ResumePublic.odt content.xml | has; then echo "FAIL: public ODT has private info"; fail=1; fi
    txt=$(mktemp); trap 'rm -f "$txt"' EXIT; pdftotext JonoFinger_ResumePrivate.pdf - > "$txt"
    grep -qF "$RESUME_PHONE" "$txt" && grep -qF "$RESUME_EMAIL" "$txt" || { echo "FAIL: private PDF is missing phone/email"; fail=1; }
    unzip -p JonoFinger_ResumePrivate.odt content.xml | grep -qF "mailto:$RESUME_EMAIL" || { echo "FAIL: private ODT is missing the email link"; fail=1; }
    [ $fail = 0 ] && echo "OK"
    exit $fail

# Fail if a committed PDF wasn't built from the current HTML (CI runs this too)
fresh:
    python3 pdfs.py check

# Run the tests
test:
    python3 -m unittest -v

# Build the public web version into _site/ (what CI deploys to Pages)
site:
    ./build_site.sh

# Build, then check
all: clean build check
