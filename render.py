#!/usr/bin/env python3
"""Render index.html for a build, filling private fields from env vars.

Private values (phone, email) never live in the repo. In index.html they are
empty elements marked data-env="VAR" inside a .private wrapper:
    --public  -> every .private wrapper is removed
    default   -> each data-env element gets the value of $VAR (an <a> also gets
                 href = data-href-prefix + value); a missing var is an error
Both modes stamp <time data-updated> with the "Updated" month from pdfs.lock (this month
if index.html changed since the last build), so the page and its PDF show the same date.
Usage: python3 render.py [--public] > out.html
"""
import os
import sys
from datetime import date
from pathlib import Path

from bs4 import BeautifulSoup

from pdfs import updated_month

HERE = Path(__file__).resolve().parent


def stamp_updated(soup: BeautifulSoup) -> None:
    month = date.fromisoformat(updated_month() + "-01")
    for el in soup.select("time[data-updated]"):
        el.string = f"{month:%B %Y}"
        el["datetime"] = f"{month:%Y-%m}"


def render(public: bool) -> str:
    soup = BeautifulSoup((HERE / "index.html").read_text(), "html.parser")
    stamp_updated(soup)
    if public:
        for el in soup.select(".private"):
            el.decompose()
        return str(soup)
    missing = []
    for el in soup.select("[data-env]"):
        var = el["data-env"]
        val = os.environ.get(var, "").strip()
        if not val:
            missing.append(var)
            continue
        el.string = val
        if el.name == "a":
            el["href"] = el.get("data-href-prefix", "") + val
    if missing:
        sys.exit(f"render.py: private build needs env vars: {', '.join(sorted(set(missing)))} (see .env.example)")
    return str(soup)


if __name__ == "__main__":
    sys.stdout.write(render("--public" in sys.argv))
