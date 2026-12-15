This is my public resume.

It is basically a trimmed down combination from these sources:

* https://www.linkedin.com/in/jfinger/
* https://jonocodes.github.io/activity/
* https://github.com/jonocodes/
* https://www.dgt.is/

## Building

The source is `index.html`. The tools come from a [flox](https://flox.dev) environment
(chromium, python with odfpy + beautifulsoup4, just, poppler-utils, unzip). Run
`flox activate`, or let direnv load it (`direnv allow`).

```sh
just build   # PDFs (via headless chromium) + editable ODTs
just check   # private values are absent from the repo and public builds, present in private ones
just all     # clean + build + check
just clean   # remove generated files
just site    # public web version into _site/ (what Pages serves)
```

Outputs, in the project root:

* `JonoFinger_ResumePublic.pdf` / `.odt`: no phone or email
* `JonoFinger_ResumePrivate.pdf` / `.odt`: with phone and email (gitignored)
* `JonoFinger_PeerFeedback_Udemy2023.pdf`: PDF of `peer-feedback.html`

## Peer feedback page

`peer-feedback.html` is the Udemy 2023 Betterworks peer feedback, copied word for word
(typos included) so it can be quoted exactly. It is a static page with no private fields.
The resume's Recommendations section links to it at
https://jonocodes.github.io/resume/peer-feedback.html, and `build_site.sh` publishes the page
and its PDF next to the resume.

## Private values

Phone and email never live in the repo. They come from env vars at build time:

```sh
cp .env.example .env   # then fill in RESUME_PHONE and RESUME_EMAIL
```

`.env` is gitignored and loaded by both direnv and `just`. Without those vars, `build.sh`
builds only the public version, and `just check` refuses to run because it needs the
values to search for.

In `index.html`, each private field is an empty element such as
`<span data-env="RESUME_PHONE">` inside a `<span class="private">` wrapper. `render.py`
fills them from the env (an `<a>` also gets `href` = `data-href-prefix` + value), or deletes
every `.private` wrapper for the public build. Both `build.sh` and `build_odt.py` go through
it. Opening `index.html` directly shows the public version: CSS hides any wrapper whose
field is empty.

## Web version (GitHub Pages)

The repo is private; only the public render is published. On every push to `main`,
`.github/workflows/pages.yml` runs `build_site.sh`, which writes `render.py --public` to
`_site/index.html`, copies in the committed public PDF/ODT, and fails if any private field
survived. On screens under 700px wide, a script at the end of `index.html` turns the two
columns into side-by-side panes you swipe between (Experience first, with a sticky
"Experience | Skills & more" switch and skills as chips); without JS it falls back to one
column, Experience first. Print and PDF are unaffected. That folder is deployed to Pages at https://jonocodes.github.io/resume/.
The workflow does not rebuild the PDF, so run `just build` and commit before pushing.
