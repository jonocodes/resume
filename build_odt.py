#!/usr/bin/env python3
"""Build an editable ODT from index.html, keeping the two-column layout.

The layout is a borderless two-column table (sidebar | main), which LibreOffice
and Word both handle well. Usage:
    python3 build_odt.py                      -> JonoFinger_ResumePrivate.odt
    python3 build_odt.py --public             -> JonoFinger_ResumePublic.odt
"""
import re
import sys
from pathlib import Path

from bs4 import BeautifulSoup, NavigableString, Tag
from odf.opendocument import OpenDocumentText
from odf.style import (FontFace, ListLevelProperties, MasterPage, PageLayout,
                       PageLayoutProperties, ParagraphProperties, Style,
                       TableCellProperties, TableColumnProperties,
                       TableProperties, TableRowProperties, TabStop, TabStops,
                       TextProperties)
from odf.table import Table, TableCell, TableColumn, TableRow
from odf.text import A, LineBreak, List, ListItem, ListLevelStyleBullet, ListStyle, P, Span, Tab

from render import render

HERE = Path(__file__).resolve().parent
PUBLIC = "--public" in sys.argv
OUT = HERE / ("JonoFinger_ResumePublic.odt" if PUBLIC else "JonoFinger_ResumePrivate.odt")

INK, MUTED, ACCENT, RULE = "#1f2328", "#5a6270", "#1f6f5c", "#d6dbe0"
FONT = "Source Sans 3"
PAGE_W, MARGIN_X, MARGIN_Y = 8.5, 0.5, 0.45
SIDE_W = 2.05
MAIN_W = PAGE_W - 2 * MARGIN_X - SIDE_W
MAIN_PAD = 0.2

doc = OpenDocumentText()
doc.fontfacedecls.addElement(FontFace(name=FONT, fontfamily=f"'{FONT}'", fontfamilygeneric="swiss", fontpitch="variable"))

# ---------- page ----------
pl = PageLayout(name="Page")
pl.addElement(PageLayoutProperties(pagewidth=f"{PAGE_W}in", pageheight="11in", printorientation="portrait",
                                   margintop=f"{MARGIN_Y}in", marginbottom=f"{MARGIN_Y}in",
                                   marginleft=f"{MARGIN_X}in", marginright=f"{MARGIN_X}in"))
doc.automaticstyles.addElement(pl)
doc.masterstyles.addElement(MasterPage(name="Standard", pagelayoutname=pl))


def pstyle(name, size=9.6, bold=False, italic=False, color=INK, before=0, after=0, align=None,
           border_bottom=None, pad_bottom=None, keep_next=False, transform=None, spacing=None, tabs=None, lh="114%"):
    s = Style(name=name, family="paragraph")
    pp = dict(margintop=f"{before}pt", marginbottom=f"{after}pt", lineheight=lh)
    if align: pp["textalign"] = align
    if border_bottom: pp["borderbottom"] = border_bottom; pp["borderleft"] = "none"; pp["borderright"] = "none"; pp["bordertop"] = "none"
    if pad_bottom is not None: pp["paddingbottom"] = f"{pad_bottom}pt"
    if keep_next: pp["keepwithnext"] = "always"
    ppe = ParagraphProperties(**pp)
    if tabs:
        ts = TabStops()
        for pos, kind in tabs:
            ts.addElement(TabStop(position=f"{pos}in", type=kind))
        ppe.addElement(ts)
    s.addElement(ppe)
    tp = dict(fontname=FONT, fontsize=f"{size}pt", color=color)
    if bold: tp["fontweight"] = "bold"
    if italic: tp["fontstyle"] = "italic"
    if transform: tp["texttransform"] = transform
    if spacing: tp["letterspacing"] = spacing
    s.addElement(TextProperties(**tp))
    doc.styles.addElement(s)
    return s


def tstyle(name, **tp):
    s = Style(name=name, family="text")
    s.addElement(TextProperties(**tp))
    doc.styles.addElement(s)
    return s


S = {
    "name": pstyle("Name", size=23, bold=True, lh="100%"),
    "tagline": pstyle("Tagline", size=11, bold=True, color=ACCENT, before=3),
    "contact": pstyle("Contact", size=9, color=MUTED, align="end", lh="140%"),
    "h2": pstyle("SectionHeading", size=9, bold=True, color=ACCENT, before=11, after=5, transform="uppercase",
                 spacing="1.2pt", border_bottom=f"0.5pt solid {RULE}", pad_bottom=2, keep_next=True),
    "h2first": pstyle("SectionHeadingFirst", size=9, bold=True, color=ACCENT, before=0, after=5, transform="uppercase",
                      spacing="1.2pt", border_bottom=f"0.5pt solid {RULE}", pad_bottom=2, keep_next=True),
    "side_label": pstyle("SideLabel", size=9, bold=True, keep_next=True),
    "side_text": pstyle("SideText", size=9, after=5),
    "body": pstyle("Body", size=9.6, after=4),
    "jobhead": pstyle("JobHead", size=9.6, before=4, after=1, keep_next=True,
                      tabs=[(MAIN_W - MAIN_PAD - 0.08, "right")]),
    "summary": pstyle("JobSummary", size=9.6, italic=True, color=MUTED, after=2, keep_next=True),
    "bullet": pstyle("Bullet", size=9.6, after=1.5),
}
T = {
    "bold": tstyle("Strong", fontweight="bold", fontname=FONT),
    "org": tstyle("Org", fontweight="bold", fontsize="10.5pt", fontname=FONT),
    "muted": tstyle("Muted", color=MUTED, fontname=FONT),
    "dates": tstyle("Dates", color=MUTED, fontsize="9pt", fontname=FONT),
    "url": tstyle("UrlText", color=ACCENT, fontsize="8.8pt", fontname=FONT),
    "post": tstyle("PostLink", color=ACCENT, fontweight="bold", textunderlinestyle="solid",
                   textunderlinewidth="auto", textunderlinecolor="font-color", fontname=FONT),
    "link": tstyle("PlainLink", color=INK, fontname=FONT),
    "anchor": tstyle("ResumeLink", textunderlinestyle="none", fontname=FONT),
    "redact": tstyle("Redacted", backgroundcolor=INK, color=INK, fontname=FONT),
}

bullets = ListStyle(name="Bullets")
lvl = ListLevelStyleBullet(level=1, bulletchar="•")
lvl.addElement(ListLevelProperties(spacebefore="0in", minlabelwidth="0.14in"))
lvl.addElement(TextProperties(fontname=FONT))
bullets.addElement(lvl)
doc.automaticstyles.addElement(bullets)


def cell_style(name, **props):
    s = Style(name=name, family="table-cell")
    s.addElement(TableCellProperties(**props))
    doc.automaticstyles.addElement(s)
    return s


def col_style(name, width):
    s = Style(name=name, family="table-column")
    s.addElement(TableColumnProperties(columnwidth=f"{width}in"))
    doc.automaticstyles.addElement(s)
    return s


def table_style(name, width):
    s = Style(name=name, family="table")
    s.addElement(TableProperties(width=f"{width}in", align="left", maybreakbetweenrows="true"))
    doc.automaticstyles.addElement(s)
    return s


row_split = Style(name="RowSplit", family="table-row")
row_split.addElement(TableRowProperties(keeptogether="auto"))
doc.automaticstyles.addElement(row_split)

# ---------- inline conversion ----------
WS = re.compile(r"\s+")


def segments(node, style=None, href=None):
    """Flatten a node into (kind, text, textstyle, href) segments."""
    out = []
    for ch in node.children:
        if isinstance(ch, NavigableString):
            t = WS.sub(" ", str(ch))
            if t:
                out.append(("t", t, style, href))
            continue
        if not isinstance(ch, Tag):
            continue
        if ch.name == "br":
            out.append(("br", "", None, None)); continue
        if ch.name in ("button", "script", "style"):
            continue
        cls = ch.get("class", [])
        st = style
        if "pii" in cls:
            if PUBLIC:
                out.append(("t", "\u00a0" * 46, T["redact"], None))
            else:
                out.extend(segments(ch.find(class_="real"), style, href))
            continue
        if "bar" in cls:
            continue
        if "tech" in cls or "sub" in cls or "dates" in cls:
            st = T["dates"] if "dates" in cls else T["muted"]
        elif "org" in cls:
            st = T["org"]
        elif ch.name == "b" or "role" in cls or "label" in cls:
            st = style if style is T["post"] else T["bold"]
        elif "url" in cls:
            st = T["url"]
        h = href
        if ch.name == "a":
            h = ch.get("href")
            if "post" in cls:
                st = T["post"]
        out.extend(segments(ch, st, h))
    return out


def emit(par, segs):
    # trim leading/trailing whitespace
    while segs and segs[0][0] == "t" and not segs[0][1].strip():
        segs = segs[1:]
    if segs and segs[0][0] == "t":
        segs = [(segs[0][0], segs[0][1].lstrip(), *segs[0][2:])] + segs[1:]
    if segs and segs[-1][0] == "t":
        segs = segs[:-1] + [(segs[-1][0], segs[-1][1].rstrip(), *segs[-1][2:])]
    prev_br = False
    for kind, text, st, href in segs:
        if kind == "br":
            par.addElement(LineBreak()); prev_br = True; continue
        if kind == "tab":
            par.addElement(Tab()); continue
        if prev_br:
            text = text.lstrip(); prev_br = False
        if not text:
            continue
        el = Span(stylename=st, text=text) if st else None
        if href:
            ast = T["post"] if st is T["post"] else T["anchor"]
            a = A(type="simple", href=href, stylename=ast, visitedstylename=ast)
            if el: a.addElement(el)
            else: a.addText(text)
            par.addElement(a)
        elif el:
            par.addElement(el)
        else:
            par.addText(text)
    return par


def para(style, node_or_segs):
    segs = node_or_segs if isinstance(node_or_segs, list) else segments(node_or_segs)
    return emit(P(stylename=style), segs)


# ---------- build ----------
soup = BeautifulSoup(render(PUBLIC), "html.parser")

# Header: name/tagline | contact
hdr = Table(name="Header", stylename=table_style("HeaderTable", PAGE_W - 2 * MARGIN_X))
hdr.addElement(TableColumn(stylename=col_style("HdrL", 4.3)))
hdr.addElement(TableColumn(stylename=col_style("HdrR", PAGE_W - 2 * MARGIN_X - 4.3)))
hc = cell_style("HdrCell", border="none", borderbottom=f"1.5pt solid {ACCENT}", paddingbottom="5pt",
                paddingleft="0in", paddingright="0in", verticalalign="bottom")
row = TableRow()
left, right = TableCell(stylename=hc), TableCell(stylename=hc)
left.addElement(para(S["name"], soup.find("h1")))
left.addElement(para(S["tagline"], soup.find(class_="tagline")))
right.addElement(para(S["contact"], soup.find(class_="contact")))
row.addElement(left); row.addElement(right); hdr.addElement(row)
doc.text.addElement(hdr)
doc.text.addElement(P(stylename=pstyle("Spacer", size=4, lh="100%")))

# Body: sidebar | main
body = Table(name="Body", stylename=table_style("BodyTable", PAGE_W - 2 * MARGIN_X))
body.addElement(TableColumn(stylename=col_style("Side", SIDE_W)))
body.addElement(TableColumn(stylename=col_style("Main", MAIN_W)))
side_cell = TableCell(stylename=cell_style("SideCell", border="none", borderright=f"0.5pt solid {RULE}",
                                           paddingleft="0in", paddingright="0.15in", verticalalign="top"))
main_cell = TableCell(stylename=cell_style("MainCell", border="none", paddingleft=f"{MAIN_PAD}in",
                                           paddingright="0in", verticalalign="top"))


def heading(cell, sec, first):
    cell.addElement(P(stylename=S["h2first"] if first else S["h2"], text=sec.find("h2").get_text(strip=True)))


aside = soup.find("aside")
for i, sec in enumerate(aside.find_all("section", recursive=False)):
    heading(side_cell, sec, i == 0)
    for el in sec.find_all(["p", "ul"], recursive=False):
        if el.name == "p":
            segs = segments(el)
            # a leading bold label becomes its own line
            if segs and segs[0][2] is T["bold"]:
                side_cell.addElement(para(S["side_label"], [segs[0]]))
                segs = segs[1:]
            side_cell.addElement(para(S["side_text"], segs))
            continue
        for li in el.find_all("li", recursive=False):
            label = li.find(class_="label")
            segs = segments(li)
            if label is not None:
                # split: everything up to and including the label -> label line; rest -> text line
                lab_segs = segments(BeautifulSoup(str(label.parent if label.parent.name == "a" else label), "html.parser"))
                n = len(lab_segs)
                side_cell.addElement(para(S["side_label"], segs[:n]))
                rest = segs[n:]
                if any(s[0] == "t" and s[1].strip() for s in rest):
                    side_cell.addElement(para(S["side_text"], rest))
            else:
                side_cell.addElement(para(S["side_text"], segs))

main = soup.find("main")
for i, sec in enumerate(main.find_all("section", recursive=False)):
    heading(main_cell, sec, i == 0)
    for el in sec.find_all(["div", "p"], recursive=False):
        cls = el.get("class", [])
        if "job" in cls:
            head = el.find(class_="job-head")
            segs = segments(head.find("div")) + [("tab", "", None, None)] + segments(head.find(class_="dates"), T["dates"])
            main_cell.addElement(para(S["jobhead"], segs))
            summ = el.find(class_="summary")
            if summ:
                main_cell.addElement(para(S["summary"], summ))
            lst = List(stylename=bullets)
            for li in el.find("ul").find_all("li", recursive=False):
                item = ListItem()
                item.addElement(para(S["bullet"], li))
                lst.addElement(item)
            main_cell.addElement(lst)
        else:
            st = T["muted"] if "sub" in cls else None
            main_cell.addElement(para(S["body"], segments(el, st)))

row = TableRow(stylename=row_split)
row.addElement(side_cell); row.addElement(main_cell); body.addElement(row)
doc.text.addElement(body)

doc.save(str(OUT))
print(OUT.name)
