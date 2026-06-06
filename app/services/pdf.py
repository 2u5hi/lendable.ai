import io
from datetime import date
from reportlab.lib.pagesizes import letter
from reportlab.lib.units import inch
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, HRFlowable
)
from reportlab.lib.enums import TA_LEFT, TA_RIGHT, TA_CENTER

# Brand colors
INDIGO = colors.HexColor("#4f46e5")
SLATE  = colors.HexColor("#1e293b")
GRAY   = colors.HexColor("#64748b")
LGRAY  = colors.HexColor("#e2e8f0")
GREEN  = colors.HexColor("#059669")
AMBER  = colors.HexColor("#d97706")
RED    = colors.HexColor("#dc2626")
WHITE  = colors.white


def _rec_color(action):
    return {
        "approve_for_review":      GREEN,
        "request_additional_docs": AMBER,
        "decline":                 RED,
    }.get(action, GRAY)


def _rec_label(action):
    return {
        "approve_for_review":      "Approve for Review",
        "request_additional_docs": "Request Additional Docs",
        "decline":                 "Decline",
    }.get(action, action or "—")


def _fmt(n):
    if n is None:
        return "—"
    return f"${n:,.0f}"


def _pct(n):
    if n is None:
        return "—"
    return f"{n:.1f}%"


def generate_application_pdf(
    borrower_name: str,
    application_id: str,
    analysis: dict,
    mlo_name: str = "",
    mlo_nmls: str = "",
    mlo_company: str = "",
) -> bytes:
    buf = io.BytesIO()
    doc = SimpleDocTemplate(
        buf,
        pagesize=letter,
        leftMargin=0.75 * inch,
        rightMargin=0.75 * inch,
        topMargin=0.75 * inch,
        bottomMargin=0.75 * inch,
    )

    styles = getSampleStyleSheet()
    normal = styles["Normal"]

    def style(name, **kw):
        return ParagraphStyle(name, parent=normal, **kw)

    h1      = style("h1",      fontSize=18, textColor=SLATE, fontName="Helvetica-Bold", spaceAfter=0)
    h2      = style("h2",      fontSize=11, textColor=SLATE, fontName="Helvetica-Bold", spaceBefore=14, spaceAfter=4)
    sub     = style("sub",     fontSize=9,  textColor=GRAY,  fontName="Helvetica")
    body    = style("body",    fontSize=9,  textColor=SLATE, fontName="Helvetica", leading=14)
    flag_s  = style("flag",    fontSize=8,  textColor=colors.HexColor("#92400e"), fontName="Helvetica", leading=12)
    meta_s  = style("meta",    fontSize=8,  textColor=GRAY,  fontName="Helvetica")
    right_s = style("right",   fontSize=8,  textColor=GRAY,  fontName="Helvetica", alignment=TA_RIGHT)

    story = []

    # ── Header ────────────────────────────────────────────────────────────────
    brand_s = style("brand", fontSize=11, textColor=INDIGO, fontName="Helvetica-Bold", alignment=TA_RIGHT, leading=16)
    mlo_combined_s = style("mlo_all", fontSize=8, textColor=GRAY, fontName="Helvetica", alignment=TA_RIGHT, leading=13)

    right_lines = ['<font name="Helvetica-Bold" size="11" color="#4f46e5">Lendable</font>']
    if mlo_name:    right_lines.append(mlo_name)
    if mlo_nmls:    right_lines.append(f"NMLS# {mlo_nmls}")
    if mlo_company: right_lines.append(mlo_company)
    right_block = Paragraph("<br/>".join(right_lines), mlo_combined_s)

    header_data = [
        [Paragraph(borrower_name, h1), right_block],
        [Paragraph(f"Application ID: {application_id}", sub), Paragraph(f"Generated {date.today().strftime('%B %d, %Y')}", right_s)],
    ]
    header_tbl = Table(header_data, colWidths=["65%", "35%"])
    header_tbl.setStyle(TableStyle([
        ("VALIGN",        (0, 0), (-1, -1), "TOP"),
        ("TOPPADDING",    (0, 0), (-1, -1), 0),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 0),
        ("BOTTOMPADDING", (0, 0), (-1, 0),  6),
    ]))
    story.append(header_tbl)
    story.append(Spacer(1, 6))
    story.append(HRFlowable(width="100%", thickness=2, color=INDIGO))
    story.append(Spacer(1, 12))

    # ── Recommendation banner ─────────────────────────────────────────────────
    action     = analysis.get("recommended_action")
    rec_color  = _rec_color(action)
    rec_label  = _rec_label(action)

    rec_tbl = Table(
        [[Paragraph("RECOMMENDATION", style("rl", fontSize=8, textColor=WHITE, fontName="Helvetica-Bold")),
          Paragraph(rec_label, style("rv", fontSize=11, textColor=WHITE, fontName="Helvetica-Bold", alignment=TA_RIGHT))]],
        colWidths=["40%", "60%"],
    )
    rec_tbl.setStyle(TableStyle([
        ("BACKGROUND",    (0, 0), (-1, -1), rec_color),
        ("TOPPADDING",    (0, 0), (-1, -1), 8),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
        ("LEFTPADDING",   (0, 0), (0, 0), 12),
        ("RIGHTPADDING",  (-1, 0), (-1, -1), 12),
        ("VALIGN",        (0, 0), (-1, -1), "MIDDLE"),
        ("ROUNDEDCORNERS", [4]),
    ]))
    story.append(rec_tbl)
    story.append(Spacer(1, 14))

    # ── Key metrics ───────────────────────────────────────────────────────────
    story.append(Paragraph("Key Metrics", h2))

    metrics = [
        ("Verified Monthly Income", _fmt(analysis.get("verified_monthly_income"))),
        ("Income Consistency",      (analysis.get("income_consistency") or "—").replace("_", " ").title()),
        ("Employment",              f"{analysis['total_months_employment']} months" if analysis.get("total_months_employment") is not None else "—"),
        ("FICO Score",              str(analysis["fico_score"]) if analysis.get("fico_score") is not None else "—"),
        ("DTI Ratio",               _pct(analysis.get("dti_ratio"))),
        ("LTV Ratio",               _pct(analysis.get("ltv_ratio"))),
    ]

    col_w = doc.width / 3
    lbl_s = style("mlbl", fontSize=7, textColor=GRAY, fontName="Helvetica", spaceAfter=3)
    val_s = style("mval", fontSize=13, textColor=SLATE, fontName="Helvetica-Bold")

    def mcell(label, value):
        return [Paragraph(label.upper(), lbl_s), Paragraph(value, val_s)]

    grid_data = [
        [mcell(*metrics[0]), mcell(*metrics[1]), mcell(*metrics[2])],
        [mcell(*metrics[3]), mcell(*metrics[4]), mcell(*metrics[5])],
    ]
    grid = Table(grid_data, colWidths=[col_w] * 3, rowHeights=[54, 54])
    grid.setStyle(TableStyle([
        ("BACKGROUND",    (0, 0), (-1, -1), colors.HexColor("#f8fafc")),
        ("GRID",          (0, 0), (-1, -1), 0.5, LGRAY),
        ("TOPPADDING",    (0, 0), (-1, -1), 10),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 10),
        ("LEFTPADDING",   (0, 0), (-1, -1), 12),
        ("RIGHTPADDING",  (0, 0), (-1, -1), 12),
        ("VALIGN",        (0, 0), (-1, -1), "TOP"),
    ]))
    story.append(grid)

    # ── Income sources ────────────────────────────────────────────────────────
    sources = analysis.get("income_sources") or []
    if sources:
        story.append(Paragraph("Income Sources", h2))
        story.append(Paragraph("  ·  ".join(sources), body))

    # ── Flags ─────────────────────────────────────────────────────────────────
    flags = analysis.get("flags") or []
    if flags:
        story.append(Paragraph(f"Flags ({len(flags)})", h2))
        flag_rows = [[Paragraph(f"▲  {f}", flag_s)] for f in flags]
        flag_tbl = Table(flag_rows, colWidths=[doc.width])
        flag_tbl.setStyle(TableStyle([
            ("BACKGROUND",    (0, 0), (-1, -1), colors.HexColor("#fffbeb")),
            ("BOX",           (0, 0), (-1, -1), 0.5, colors.HexColor("#fde68a")),
            ("LINEBELOW",     (0, 0), (-1, -2), 0.25, colors.HexColor("#fde68a")),
            ("TOPPADDING",    (0, 0), (-1, -1), 5),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
            ("LEFTPADDING",   (0, 0), (-1, -1), 10),
        ]))
        story.append(flag_tbl)

    # ── Qualification notes ───────────────────────────────────────────────────
    notes = analysis.get("qualification_notes")
    if notes:
        story.append(Paragraph("Underwriting Summary", h2))
        story.append(Paragraph(notes, body))

    # ── Remediation plan ──────────────────────────────────────────────────────
    plan = analysis.get("remediation_plan") or {}
    conditions = plan.get("conditions_to_close") or []
    blockers   = plan.get("blockers") or []

    if conditions:
        story.append(Paragraph("Conditions to Close", h2))
        for i, c in enumerate(conditions, 1):
            story.append(Paragraph(f"{i}.  {c}", body))
            story.append(Spacer(1, 3))

    elif blockers:
        story.append(Paragraph("Path to Qualification", h2))

        hdr_s  = style("th", fontSize=8, textColor=WHITE,  fontName="Helvetica-Bold")
        cell_s = style("td", fontSize=8, textColor=SLATE,  fontName="Helvetica", leading=11)
        pri_s  = style("pr", fontSize=7, textColor=WHITE,  fontName="Helvetica-Bold", alignment=TA_CENTER)

        pri_bg = {"critical": RED, "high": AMBER, "medium": colors.HexColor("#3b82f6")}

        col_w = [0.75*inch, 1.5*inch, 3.6*inch, 0.95*inch]
        blocker_data = [[Paragraph(h, hdr_s) for h in ("Priority", "Issue", "Action", "Timeline")]]
        for b in blockers:
            blocker_data.append([
                Paragraph(b.get("priority", "").upper(), pri_s),
                Paragraph(b.get("issue", ""),   cell_s),
                Paragraph(b.get("action", ""),  cell_s),
                Paragraph(b.get("timeline", ""), cell_s),
            ])

        blocker_tbl = Table(blocker_data, colWidths=col_w)
        ts = TableStyle([
            ("BACKGROUND",    (0, 0), (-1, 0),  SLATE),
            ("TOPPADDING",    (0, 0), (-1, -1), 5),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
            ("LEFTPADDING",   (0, 0), (-1, -1), 6),
            ("RIGHTPADDING",  (0, 0), (-1, -1), 6),
            ("GRID",          (0, 0), (-1, -1), 0.25, LGRAY),
            ("VALIGN",        (0, 0), (-1, -1), "TOP"),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [WHITE, colors.HexColor("#f8fafc")]),
        ])
        for i, b in enumerate(blockers, 1):
            bg = pri_bg.get(b.get("priority", ""), GRAY)
            ts.add("BACKGROUND", (0, i), (0, i), bg)
        blocker_tbl.setStyle(ts)
        story.append(blocker_tbl)

        if plan.get("earliest_reapply"):
            story.append(Spacer(1, 6))
            story.append(Paragraph(f"Earliest reapply: {plan['earliest_reapply']}", meta_s))

        alts = plan.get("alternative_products") or []
        if alts:
            story.append(Spacer(1, 6))
            story.append(Paragraph("May qualify for:", style("altlbl", fontSize=8, textColor=GRAY, fontName="Helvetica-Bold")))
            for alt in alts:
                story.append(Paragraph(f"· {alt}", style("alt", fontSize=8, textColor=SLATE, fontName="Helvetica", leading=12)))

    # ── Footer ────────────────────────────────────────────────────────────────
    story.append(Spacer(1, 20))
    story.append(HRFlowable(width="100%", thickness=0.5, color=LGRAY))
    story.append(Spacer(1, 6))
    mlo_credit = ""
    if mlo_name:
        mlo_credit = f"Prepared by {mlo_name}"
        if mlo_nmls:    mlo_credit += f", NMLS# {mlo_nmls}"
        if mlo_company: mlo_credit += f" | {mlo_company}"
        mlo_credit += "  ·  "
    story.append(Paragraph(
        f"{mlo_credit}Generated by Lendable  ·  "
        "This report does not constitute a loan commitment or approval.",
        style("footer", fontSize=7, textColor=GRAY, fontName="Helvetica"),
    ))

    doc.build(story)
    return buf.getvalue()
