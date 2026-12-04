"""Render the editable review Markdown to readable PDFs using bundled ReportLab."""

import argparse
import re
from pathlib import Path
from xml.sax.saxutils import escape

from reportlab.graphics.shapes import Drawing, Line, Polygon, Rect, String
from reportlab.lib import colors
from reportlab.lib.styles import ParagraphStyle
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle


def inline(text):
    for original, replacement in {"−": "-", "≈": " aprox. ", "≤": "<=", "≥": ">="}.items():
        text = text.replace(original, replacement)
    text = escape(text)
    text = re.sub(r"`([^`]+)`", r'<font name="Courier" size="9">\1</font>', text)
    text = re.sub(r"\*\*([^*]+)\*\*", r"<b>\1</b>", text)
    return text


def diagram():
    d = Drawing(468, 180)
    boxes = [
        (0, 120, "Modelo DSS"),
        (175, 120, "Motor nativo"),
        (350, 120, "SQL / RDF"),
        (0, 25, "Interfaz / Ollama"),
        (175, 25, "Factibilidad / J"),
        (350, 25, "MILP / carteras"),
    ]
    for x, y, title in boxes:
        d.add(
            Rect(
                x,
                y,
                115,
                38,
                fillColor=colors.HexColor("#f2f5f7"),
                strokeColor=colors.HexColor("#31485a"),
            )
        )
        d.add(
            String(x + 57.5, y + 15, title, textAnchor="middle", fontName="Times-Bold", fontSize=10)
        )
    for x1, y1, x2, y2 in [
        (115, 139, 173, 139),
        (290, 139, 348, 139),
        (407, 120, 407, 65),
        (350, 44, 234, 118),
        (233, 120, 233, 65),
        (175, 44, 117, 44),
    ]:
        d.add(Line(x1, y1, x2, y2, strokeColor=colors.HexColor("#305c77")))
        # Arrowheads follow the segment direction.
        import math

        angle = math.atan2(y2 - y1, x2 - x1)
        points = [
            x2,
            y2,
            x2 - 6 * math.cos(angle - 0.5),
            y2 - 6 * math.sin(angle - 0.5),
            x2 - 6 * math.cos(angle + 0.5),
            y2 - 6 * math.sin(angle + 0.5),
        ]
        d.add(
            Polygon(
                points, fillColor=colors.HexColor("#305c77"), strokeColor=colors.HexColor("#305c77")
            )
        )
    d.add(
        String(
            0,
            3,
            "Las consignas regresan al motor; SQL/RDF conserva resultados y decisiones.",
            fontName="Times-Roman",
            fontSize=10,
        )
    )
    return d


def render(path):
    body = ParagraphStyle(
        "ReviewBody",
        fontName="Times-Roman",
        fontSize=12,
        leading=15.4,
        spaceAfter=7,
        splitLongWords=True,
        allowWidows=0,
        allowOrphans=0,
    )
    headings = {
        1: ParagraphStyle(
            "ReviewTitle",
            parent=body,
            fontName="Times-Bold",
            fontSize=18,
            leading=22,
            spaceAfter=14,
            keepWithNext=True,
        ),
        2: ParagraphStyle(
            "ReviewH1",
            parent=body,
            fontName="Times-Bold",
            fontSize=15,
            leading=18,
            spaceBefore=12,
            spaceAfter=7,
            keepWithNext=True,
        ),
        3: ParagraphStyle(
            "ReviewH2",
            parent=body,
            fontName="Times-Bold",
            fontSize=12.5,
            leading=16,
            spaceBefore=10,
            spaceAfter=6,
            keepWithNext=True,
        ),
    }
    code = ParagraphStyle(
        "ReviewCode",
        fontName="Courier",
        fontSize=8.5,
        leading=11.5,
        leftIndent=7,
        rightIndent=7,
        spaceAfter=1,
        backColor=colors.HexColor("#f5f5f5"),
        splitLongWords=True,
    )
    cell = ParagraphStyle("ReviewCell", parent=body, fontSize=10, leading=12.5, spaceAfter=0)
    header = ParagraphStyle("ReviewCellHead", parent=cell, fontName="Times-Bold")
    lines = path.read_text(encoding="utf-8-sig").splitlines()
    story = []
    i = 0
    while i < len(lines):
        line = lines[i]
        if not line.strip():
            i += 1
            continue
        if line.startswith("```"):
            language = line[3:].strip()
            block = []
            i += 1
            while i < len(lines) and not lines[i].startswith("```"):
                block.append(lines[i])
                i += 1
            if language == "mermaid":
                story.append(diagram())
            else:
                story.append(Spacer(1, 5))
                for row in block:
                    story.append(Paragraph(escape(row).replace(" ", "&#160;") or "&#160;", code))
                story.append(Spacer(1, 7))
            i += 1
            continue
        if line.startswith("|"):
            table = []
            while i < len(lines) and lines[i].startswith("|"):
                row = lines[i].strip().strip("|").split("|")
                if not all(re.fullmatch(r"\s*[-:]+\s*", x) for x in row):
                    table.append(
                        [Paragraph(inline(x.strip()), header if not table else cell) for x in row]
                    )
                i += 1
            padding = 2 if "Término" in lines[i - len(table) - 1] else 4
            width = 468 / len(table[0])
            t = Table(table, colWidths=[width] * len(table[0]), repeatRows=1, hAlign="LEFT")
            t.setStyle(
                TableStyle(
                    [
                        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#e5e9ec")),
                        ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#c7cdd2")),
                        ("VALIGN", (0, 0), (-1, -1), "TOP"),
                        ("LEFTPADDING", (0, 0), (-1, -1), 4),
                        ("RIGHTPADDING", (0, 0), (-1, -1), 4),
                        ("TOPPADDING", (0, 0), (-1, -1), padding),
                        ("BOTTOMPADDING", (0, 0), (-1, -1), padding),
                    ]
                )
            )
            story.append(Spacer(1, 1))
            story.extend([t, Spacer(1, 9)])
            continue
        match = re.match(r"^(#{1,3}) (.*)", line)
        if match:
            story.append(Paragraph(inline(match[2]), headings[len(match[1])]))
            i += 1
            continue
        paragraph = [line]
        i += 1
        while i < len(lines) and lines[i].strip() and not lines[i].startswith(("#", "|", "```")):
            paragraph.append(lines[i])
            i += 1
        story.append(Paragraph(inline(" ".join(paragraph)), body))
    pdf = path.with_suffix(".pdf")

    def footer(canvas, doc):
        canvas.setFont("Times-Roman", 9)
        canvas.drawString(72, 42, "Revisión experimental local. Fuente editable: Markdown.")
        canvas.drawRightString(540, 42, str(doc.page))

    while story and isinstance(story[-1], Spacer):
        story.pop()
    doc = SimpleDocTemplate(
        str(pdf),
        pagesize=(612, 792),
        leftMargin=72,
        rightMargin=72,
        topMargin=62,
        bottomMargin=62,
        title=lines[0].lstrip("# "),
        author="",
    )
    doc.build(story, onFirstPage=footer, onLaterPages=footer)
    print(pdf)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("files", type=Path, nargs="+")
    for file in p.parse_args().files:
        render(file)
