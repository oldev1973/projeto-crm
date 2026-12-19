"""Proposta comercial em PDF, gerada em memória com ReportLab."""

from io import BytesIO
from pathlib import Path
from textwrap import wrap
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.enums import TA_RIGHT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.utils import ImageReader
from reportlab.platypus import BaseDocTemplate, Frame, PageTemplate, Paragraph, Spacer, Table, TableStyle

from models.products import format_price
from models.quotes import format_local_date


BLUE = colors.HexColor("#2563EB")
NAVY = colors.HexColor("#0F172A")
SLATE = colors.HexColor("#475569")
LIGHT = colors.HexColor("#EFF6FF")
RULE = colors.HexColor("#CBD5E1")
STATUS_COLORS = {
    "Enviado": (colors.HexColor("#DBEAFE"), colors.HexColor("#1D4ED8")),
    "Aprovado": (colors.HexColor("#D1FAE5"), colors.HexColor("#047857")),
    "Recusado": (colors.HexColor("#FEE2E2"), colors.HexColor("#B91C1C")),
}
PAGE_WIDTH, PAGE_HEIGHT = A4
MARGIN = 42
CONTENT_WIDTH = PAGE_WIDTH - 2 * MARGIN


def safe_text(value):
    return escape(str(value or "")).replace("\n", "<br/>")


def description_chunks(value):
    """Limita a altura de cada linha da tabela sem perder texto ou quebras."""
    if not value:
        return []
    chunks = []
    for line in str(value).splitlines():
        if not line:
            if chunks and chunks[-1] != "":
                chunks.append("")
            continue
        chunks.extend(
            wrap(
                line, width=180, break_long_words=True,
                break_on_hyphens=False, replace_whitespace=False,
                drop_whitespace=False,
            ) or [""]
        )
    return chunks


def styles():
    return {
        "eyebrow": ParagraphStyle(
            "eyebrow", fontName="Helvetica-Bold", fontSize=8, leading=11,
            textColor=BLUE, spaceAfter=5,
        ),
        "title": ParagraphStyle(
            "title", fontName="Helvetica-Bold", fontSize=23, leading=28,
            textColor=NAVY, splitLongWords=1,
        ),
        "section": ParagraphStyle(
            "section", fontName="Helvetica-Bold", fontSize=11, leading=15,
            textColor=NAVY, spaceAfter=8, keepWithNext=1,
        ),
        "body": ParagraphStyle(
            "body", fontName="Helvetica", fontSize=9, leading=14,
            textColor=SLATE, splitLongWords=1,
        ),
        "strong": ParagraphStyle(
            "strong", fontName="Helvetica-Bold", fontSize=10, leading=14,
            textColor=NAVY, splitLongWords=1,
        ),
        "table_header": ParagraphStyle(
            "table_header", fontName="Helvetica-Bold", fontSize=8, leading=10,
            textColor=NAVY,
        ),
        "table_header_right": ParagraphStyle(
            "table_header_right", fontName="Helvetica-Bold", fontSize=8,
            leading=10, textColor=NAVY, alignment=TA_RIGHT,
        ),
        "table_number": ParagraphStyle(
            "table_number", fontName="Helvetica", fontSize=8, leading=11,
            textColor=NAVY, alignment=TA_RIGHT,
        ),
        "total": ParagraphStyle(
            "total", fontName="Helvetica-Bold", fontSize=16, leading=20,
            textColor=BLUE, alignment=TA_RIGHT,
        ),
    }


def draw_logo(canvas, company, x, y, size=44):
    logo = str(company.get("COMPANY_LOGO") or "").strip()
    if logo:
        path = Path(logo)
        if not path.is_absolute():
            path = Path(company["PROJECT_ROOT"]) / path
        if path.suffix.lower() in {".png", ".jpg", ".jpeg"} and path.is_file():
            try:
                image = ImageReader(str(path))
                width, height = image.getSize()
                scale = min(size / width, size / height)
                draw_width, draw_height = width * scale, height * scale
                canvas.drawImage(
                    image,
                    x + (size - draw_width) / 2,
                    y + (size - draw_height) / 2,
                    width=draw_width,
                    height=draw_height,
                    mask="auto",
                )
                return
            except (OSError, ValueError, TypeError):
                pass
    canvas.setFillColor(BLUE)
    canvas.roundRect(x, y, size, size, 11, stroke=0, fill=1)
    canvas.setFillColor(colors.white)
    canvas.setFont("Helvetica-Bold", 21)
    initial = (str(company.get("COMPANY_NAME") or "E")[:1]).upper()
    canvas.drawCentredString(x + size / 2, y + 13, initial)


def draw_page(canvas, doc, quote, company):
    canvas.saveState()
    draw_logo(canvas, company, MARGIN, PAGE_HEIGHT - 78)
    name_style = ParagraphStyle(
        "company_name", fontName="Helvetica-Bold", fontSize=14,
        leading=17, textColor=NAVY, splitLongWords=1,
    )
    detail_style = ParagraphStyle(
        "company_details", fontName="Helvetica", fontSize=8,
        leading=11, textColor=SLATE, splitLongWords=1,
    )
    x = MARGIN + 59
    width = CONTENT_WIDTH - 59
    top = PAGE_HEIGHT - 37
    company_name = Paragraph(safe_text(company.get("COMPANY_NAME")), name_style)
    _, height = company_name.wrap(width, 70)
    company_name.drawOn(canvas, x, top - height)
    contact = "  |  ".join(
        safe_text(company.get(key))
        for key in ("COMPANY_EMAIL", "COMPANY_PHONE")
        if company.get(key)
    )
    details = [contact, safe_text(company.get("COMPANY_ADDRESS"))]
    details = [line for line in details if line]
    details_para = Paragraph("<br/>".join(details), detail_style)
    _, details_height = details_para.wrap(width, 60)
    details_para.drawOn(canvas, x, top - height - 4 - details_height)
    canvas.setStrokeColor(RULE)
    canvas.setLineWidth(0.7)
    canvas.line(MARGIN, PAGE_HEIGHT - 111, PAGE_WIDTH - MARGIN, PAGE_HEIGHT - 111)
    canvas.line(MARGIN, 43, PAGE_WIDTH - MARGIN, 43)
    canvas.setFont("Helvetica", 8)
    canvas.setFillColor(SLATE)
    canvas.drawString(MARGIN, 29, f"Orçamento #{quote['id']} | {company.get('COMPANY_NAME', '')}")
    canvas.drawRightString(PAGE_WIDTH - MARGIN, 29, f"Página {doc.page}")
    canvas.restoreState()


def build_quote_pdf(quote, items, company):
    """Retorna um BytesIO pronto para download, sem salvar o PDF no disco."""
    output = BytesIO()
    document = BaseDocTemplate(
        output,
        pagesize=A4,
        leftMargin=MARGIN,
        rightMargin=MARGIN,
        topMargin=137,
        bottomMargin=58,
        title=f"Orçamento #{quote['id']}",
        author=str(company.get("COMPANY_NAME") or "CRM"),
    )
    frame = Frame(
        MARGIN, 58, CONTENT_WIDTH, PAGE_HEIGHT - 137 - 58,
        id="proposal_body",
    )
    document.addPageTemplates(PageTemplate(
        id="proposal", frames=[frame], pagesize=A4,
        onPage=lambda canvas, doc: draw_page(canvas, doc, quote, company),
    ))
    style = styles()
    status_background, status_foreground = STATUS_COLORS[quote["status"]]
    status_style = ParagraphStyle(
        "status", fontName="Helvetica-Bold", fontSize=9, leading=12,
        textColor=status_foreground, alignment=TA_RIGHT,
    )
    header = Table(
        [[
            Paragraph(f"ORÇAMENTO #{quote['id']}", style["title"]),
            Paragraph(safe_text(quote["status"]), status_style),
        ]],
        colWidths=[CONTENT_WIDTH - 115, 115],
        hAlign="LEFT",
    )
    header.setStyle(TableStyle([
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("LEFTPADDING", (0, 0), (0, 0), 0),
        ("RIGHTPADDING", (0, 0), (0, 0), 10),
        ("BACKGROUND", (1, 0), (1, 0), status_background),
        ("LEFTPADDING", (1, 0), (1, 0), 10),
        ("RIGHTPADDING", (1, 0), (1, 0), 10),
        ("TOPPADDING", (1, 0), (1, 0), 8),
        ("BOTTOMPADDING", (1, 0), (1, 0), 8),
    ]))
    story = [
        Paragraph("PROPOSTA COMERCIAL", style["eyebrow"]),
        header,
        Spacer(1, 7),
        Paragraph(f"Data: {format_local_date(quote['created_at'])}", style["body"]),
        Spacer(1, 20),
    ]

    client_lines = [
        Paragraph("CLIENTE", style["eyebrow"]),
        Paragraph(safe_text(quote["client_name"]), style["strong"]),
    ]
    if quote["client_company"]:
        client_lines.append(Paragraph(safe_text(quote["client_company"]), style["body"]))
    client_lines.append(Paragraph(safe_text(quote["client_email"]), style["body"]))
    client_lines.append(Paragraph(safe_text(quote["client_phone"]), style["body"]))
    client_box = Table([[client_lines]], colWidths=[CONTENT_WIDTH], hAlign="LEFT")
    client_box.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#F8FAFC")),
        ("BOX", (0, 0), (-1, -1), 0.6, RULE),
        ("LEFTPADDING", (0, 0), (-1, -1), 15),
        ("RIGHTPADDING", (0, 0), (-1, -1), 15),
        ("TOPPADDING", (0, 0), (-1, -1), 13),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 13),
    ]))
    story.extend([client_box, Spacer(1, 21), Paragraph("Itens da proposta", style["section"])])

    column_widths = [CONTENT_WIDTH * part for part in (0.50, 0.09, 0.19, 0.22)]
    table_header = Table([[
        Paragraph("PRODUTO / SERVIÇO", style["table_header"]),
        Paragraph("QTD.", style["table_header_right"]),
        Paragraph("UNITÁRIO", style["table_header_right"]),
        Paragraph("SUBTOTAL", style["table_header_right"]),
    ]], colWidths=column_widths, hAlign="LEFT")
    table_header.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), LIGHT),
        ("LINEBELOW", (0, 0), (-1, -1), 0.8, RULE),
        ("LEFTPADDING", (0, 0), (-1, -1), 8),
        ("RIGHTPADDING", (0, 0), (-1, -1), 8),
        ("TOPPADDING", (0, 0), (-1, -1), 10),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 10),
    ]))
    story.append(table_header)
    for index, item in enumerate(items):
        description_parts = description_chunks(item["product_description"])
        label = f"<b>{safe_text(item['product_name'])}</b>"
        if description_parts:
            label += f"<br/><font color='#64748B'>{safe_text(description_parts[0])}</font>"
        background = colors.white if index % 2 == 0 else colors.HexColor("#F8FAFC")
        rows = [[
            Paragraph(label, style["body"]),
            Paragraph(str(item["quantity"]), style["table_number"]),
            Paragraph(f"R$ {format_price(item['unit_price_cents'])}", style["table_number"]),
            Paragraph(f"R$ {format_price(item['line_total_cents'])}", style["table_number"]),
        ]]
        for part in description_parts[1:]:
            continuation = (
                f"<font color='#64748B'><b>{safe_text(item['product_name'])} (continuação)</b></font>"
            )
            if part:
                continuation += f"<br/><font color='#64748B'>{safe_text(part)}</font>"
            rows.append([Paragraph(continuation, style["body"]), "", "", ""])
        for row in rows:
            row_table = Table([row], colWidths=column_widths, hAlign="LEFT")
            row_table.setStyle(TableStyle([
                ("BACKGROUND", (0, 0), (-1, -1), background),
                ("LINEBELOW", (0, 0), (-1, -1), 0.35, RULE),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("LEFTPADDING", (0, 0), (-1, -1), 8),
                ("RIGHTPADDING", (0, 0), (-1, -1), 8),
                ("TOPPADDING", (0, 0), (-1, -1), 8),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
            ]))
            story.append(row_table)
    story.append(Spacer(1, 17))
    total = Table(
        [[Paragraph("TOTAL", style["strong"]), Paragraph(f"R$ {format_price(quote['total_cents'])}", style["total"])]],
        colWidths=[CONTENT_WIDTH * 0.57, CONTENT_WIDTH * 0.43],
        hAlign="LEFT",
    )
    total.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), LIGHT),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("LEFTPADDING", (0, 0), (-1, -1), 13),
        ("RIGHTPADDING", (0, 0), (-1, -1), 13),
        ("TOPPADDING", (0, 0), (-1, -1), 12),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 12),
    ]))
    story.append(total)
    if quote["notes"]:
        story.extend([
            Spacer(1, 20),
            Paragraph("Observações adicionais", style["section"]),
            Paragraph(safe_text(quote["notes"]), style["body"]),
        ])
    document.build(story)
    output.seek(0)
    return output
