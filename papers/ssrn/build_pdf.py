"""Build the SSRN working-paper PDF from stranded_homeowners_draft.md.

Usage: .venv/bin/python papers/ssrn/build_pdf.py
"""
import re
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import inch
from reportlab.platypus import (KeepTogether, ListFlowable, ListItem, Paragraph,
                                SimpleDocTemplate, Spacer, Table, TableStyle)

HERE = Path(__file__).parent
SRC = HERE / "stranded_homeowners_draft.md"
OUT = HERE / "Merchant_Stranded_Homeowners_SSRN.pdf"
CONTACT = "info@mujahidmerchant.com"

FONT, BOLD, ITAL = "Times-Roman", "Times-Bold", "Times-Italic"
body = ParagraphStyle("body", fontName=FONT, fontSize=11, leading=15, alignment=TA_JUSTIFY,
                      spaceAfter=7)
small = ParagraphStyle("small", parent=body, fontSize=9.5, leading=12, alignment=0)
ref = ParagraphStyle("ref", parent=body, fontSize=9.5, leading=12, alignment=0,
                     leftIndent=14, firstLineIndent=-14, spaceAfter=4)
h2 = ParagraphStyle("h2", fontName=BOLD, fontSize=12.5, leading=16, spaceBefore=12, spaceAfter=6)
title_st = ParagraphStyle("title", fontName=BOLD, fontSize=16, leading=21, alignment=TA_CENTER,
                          spaceAfter=12)
center = ParagraphStyle("center", parent=body, alignment=TA_CENTER, spaceAfter=3)
abstract = ParagraphStyle("abstract", parent=body, fontSize=10.5, leading=14, leftIndent=24,
                          rightIndent=24)
cell = ParagraphStyle("cell", fontName=FONT, fontSize=9.5, leading=12)
cell_b = ParagraphStyle("cellb", parent=cell, fontName=BOLD)


def inline(s):
    s = s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    s = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", s)
    s = re.sub(r"(?<![\w*])\*(?!\s)(.+?)(?<!\s)\*(?![\w*])", r"<i>\1</i>", s)
    s = re.sub(r"`([^`]+)`", r"<font face='Courier' size='9'>\1</font>", s)
    s = re.sub(r"(https?://[^\s)]+?)([.,;]?)(?=\s|$|\))",
               r"<link href='\1' color='#1a4c8b'>\1</link>\2", s)
    return s


def parse(md):
    fm = re.match(r"---\n(.*?)\n---\n", md, re.S)
    meta = dict(re.findall(r'(\w+): "(.*)"', fm.group(1)))
    return meta, md[fm.end():]


def table(lines):
    rows = [[c.strip() for c in l.strip().strip("|").split("|")] for l in lines
            if not re.match(r"^\|[\s\-|:]+\|$", l.strip())]
    data = [[Paragraph(inline(c), cell_b if i == 0 or j == 0 and False else cell)
             for j, c in enumerate(r)] for i, r in enumerate(rows)]
    ncol = len(rows[0])
    widths = [2.6 * inch] + [(6.5 - 2.6) / (ncol - 1) * inch] * (ncol - 1)
    t = Table(data, colWidths=widths, hAlign="CENTER")
    t.setStyle(TableStyle([
        ("LINEABOVE", (0, 0), (-1, 0), 0.8, colors.black),
        ("LINEBELOW", (0, 0), (-1, 0), 0.5, colors.black),
        ("LINEBELOW", (0, -1), (-1, -1), 0.8, colors.black),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("TOPPADDING", (0, 0), (-1, -1), 2), ("BOTTOMPADDING", (0, 0), (-1, -1), 2),
    ]))
    return t


def build():
    meta, text = parse(SRC.read_text())
    story = [Paragraph(inline(meta["title"]), title_st)]
    author, _, rest = meta["author"].partition(", ")
    story += [Paragraph(f"<b>{author}</b>", center),
              Paragraph(inline(rest), center),
              Paragraph(f"Correspondence: {CONTACT}", center),
              Paragraph(inline(meta["date"]), center), Spacer(1, 10)]

    blocks = re.split(r"\n\s*\n", text.strip())
    section = None
    pending_caption = None
    for b in blocks:
        lines = b.split("\n")
        if b.startswith("## "):
            section = b[3:].strip()
            story.append(Paragraph(inline(section), h2))
            continue
        if b.lstrip().startswith("|"):
            t = table(lines)
            story.append(KeepTogether([p for p in [pending_caption, t] if p] + [Spacer(1, 8)]))
            pending_caption = None
            continue
        if b.startswith("- "):
            items, cur = [], None
            for l in lines:
                if l.startswith("- "):
                    cur = l[2:]
                    items.append(cur)
                else:
                    items[-1] += " " + l.strip()
            if section == "References":
                story += [Paragraph(inline(i), ref) for i in items]
            else:
                story.append(ListFlowable(
                    [ListItem(Paragraph(inline(i), body), leftIndent=14) for i in items],
                    bulletType="bullet", bulletFontSize=8, leftIndent=14, start="•"))
            continue
        para = " ".join(l.strip() for l in lines)
        if re.match(r"^\*\*Table \d", para):
            pending_caption = Paragraph(inline(para), ParagraphStyle("cap", parent=body,
                                                                    alignment=TA_CENTER))
            continue
        style = abstract if section == "Abstract" else body
        if section == "Data and code availability":
            style = small
        story.append(Paragraph(inline(para), style))

    def page(c, doc):
        c.saveState()
        c.setFont(FONT, 9)
        c.drawCentredString(letter[0] / 2, 0.55 * inch, str(doc.page))
        c.restoreState()

    doc = SimpleDocTemplate(str(OUT), pagesize=letter, leftMargin=inch, rightMargin=inch,
                            topMargin=inch, bottomMargin=inch, title=meta["title"],
                            author=author, subject="Working paper",
                            keywords="natural disasters, mortgage default, flood insurance, FEMA")
    doc.build(story, onFirstPage=page, onLaterPages=page)
    print(OUT)


if __name__ == "__main__":
    build()
