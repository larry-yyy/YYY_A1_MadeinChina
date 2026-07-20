import os
from io import BytesIO
from PyPDF2 import PdfReader, PdfWriter
from reportlab.pdfgen import canvas
from reportlab.lib import colors

STANDARD_FONTS = [
    "Helvetica",
    "Helvetica-Bold",
    "Helvetica-Oblique",
    "Times-Roman",
    "Times-Bold",
    "Times-Italic",
    "Courier",
    "Courier-Bold",
    "Symbol",
    "ZapfDingbats",
]


def resolve_font_name(base_font, bold, italic):
    if base_font.startswith("Helvetica"):
        if bold and italic:
            return "Helvetica-BoldOblique"
        if bold:
            return "Helvetica-Bold"
        if italic:
            return "Helvetica-Oblique"
        return "Helvetica"
    if base_font.startswith("Times"):
        if bold and italic:
            return "Times-BoldItalic"
        if bold:
            return "Times-Bold"
        if italic:
            return "Times-Italic"
        return "Times-Roman"
    if base_font.startswith("Courier"):
        if bold and italic:
            return "Courier-BoldOblique"
        if bold:
            return "Courier-Bold"
        if italic:
            return "Courier-Oblique"
        return "Courier"
    return base_font


def parse_page_token(token, total_pages):
    token = token.strip().lower()
    if token in ("first", "首", "第一页"):
        return 0
    if token in ("last", "最后", "最后一页"):
        return total_pages - 1
    if token.isdigit():
        n = int(token)
        return max(0, min(total_pages - 1, n - 1))
    return None


def parse_page_range(page_range, total_pages):
    if not page_range or not page_range.strip():
        return list(range(total_pages))
    text = page_range.replace("，", ",").replace(" ", "").lower()
    if text in ("all", "全部"):
        return list(range(total_pages))

    pages = set()
    for part in text.split(','):
        if not part:
            continue
        if '-' in part:
            start_str, end_str = part.split('-', 1)
            start = parse_page_token(start_str, total_pages)
            end = parse_page_token(end_str, total_pages)
            if start is None or end is None:
                continue
            begin, finish = min(start, end), max(start, end)
            for i in range(begin, finish + 1):
                if 0 <= i < total_pages:
                    pages.add(i)
        else:
            idx = parse_page_token(part, total_pages)
            if idx is not None and 0 <= idx < total_pages:
                pages.add(idx)
    if not pages:
        return list(range(total_pages))
    return sorted(pages)


def create_overlay_pdf_bytes(
    page_width,
    page_height,
    text,
    x,
    y,
    font_name,
    font_size,
    color,
    opacity,
    align,
    strike,
    rotation,
):
    return create_multi_overlay_pdf_bytes(
        page_width,
        page_height,
        text,
        font_name,
        font_size,
        color,
        opacity,
        [
            {
                "x": x,
                "y": y,
                "align": align,
                "rotation": rotation,
                "strike": strike,
            }
        ],
    )


def create_multi_overlay_pdf_bytes(
    page_width,
    page_height,
    text,
    font_name,
    font_size,
    color,
    opacity,
    label_specs,
):
    packet = BytesIO()
    c = canvas.Canvas(packet, pagesize=(page_width, page_height))
    c.setFont(font_name, font_size)
    c.setFillColor(colors.HexColor(color))
    c.setFillAlpha(opacity)

    lines = text.replace('\r\n', '\n').splitlines() or ['']
    line_height = font_size * 1.2

    for spec in label_specs:
        x = spec.get("x", 0)
        y = spec.get("y", 0)
        align = spec.get("align", "左对齐")
        rotation = spec.get("rotation", 0) % 360
        strike = spec.get("strike", False)

        c.saveState()
        c.translate(x, y)
        if rotation:
            c.rotate(rotation)

        for index, line in enumerate(lines):
            line_y = -index * line_height
            width = c.stringWidth(line, font_name, font_size)
            if align == "居中":
                c.drawCentredString(0, line_y, line)
                if strike:
                    c.setStrokeColor(colors.HexColor(color))
                    c.setLineWidth(max(0.5, font_size / 15))
                    c.line(-width / 2, line_y + font_size * 0.3, width / 2, line_y + font_size * 0.3)
            elif align == "右对齐":
                c.drawRightString(0, line_y, line)
                if strike:
                    c.setStrokeColor(colors.HexColor(color))
                    c.setLineWidth(max(0.5, font_size / 15))
                    c.line(-width, line_y + font_size * 0.3, 0, line_y + font_size * 0.3)
            else:
                c.drawString(0, line_y, line)
                if strike:
                    c.setStrokeColor(colors.HexColor(color))
                    c.setLineWidth(max(0.5, font_size / 15))
                    c.line(0, line_y + font_size * 0.3, width, line_y + font_size * 0.3)

        c.restoreState()

    c.save()
    packet.seek(0)
    return packet


def add_text_to_pdf(
    input_pdf_path,
    output_pdf_path,
    text,
    label_specs,
    font_size,
    font_name,
    page_range,
    color,
    opacity,
    strike,
):
    with open(input_pdf_path, "rb") as f:
        existing_pdf = PdfReader(f)
        total_pages = len(existing_pdf.pages)
        pages_to_modify = parse_page_range(page_range, total_pages)
        output = PdfWriter()
        overlay_cache = {}

        for page_index, page in enumerate(existing_pdf.pages):
            if page_index in pages_to_modify:
                page_width = float(page.mediabox.width)
                page_height = float(page.mediabox.height)
                key = (page_width, page_height, tuple((spec.get('x', 0), spec.get('y', 0), spec.get('align', '左对齐'), spec.get('rotation', 0), spec.get('strike', False)) for spec in label_specs))
                overlay_reader = overlay_cache.get(key)
                if overlay_reader is None:
                    overlay_reader = PdfReader(
                        create_multi_overlay_pdf_bytes(
                            page_width,
                            page_height,
                            text,
                            font_name,
                            font_size,
                            color,
                            opacity,
                            label_specs,
                        )
                    )
                    overlay_cache[key] = overlay_reader
                page.merge_page(overlay_reader.pages[0])
            output.add_page(page)

        with open(output_pdf_path, "wb") as out_f:
            output.write(out_f)
