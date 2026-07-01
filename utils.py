# =============================================================================
# RankPilot — utils.py
# Utility functions: CSV saving, PDF export, colour helpers, formatting
# =============================================================================

import os
import re
import pandas as pd
from datetime import datetime

# Ensure data directory exists
DATA_DIR = "data"
os.makedirs(DATA_DIR, exist_ok=True)


# ── CSV Helpers ────────────────────────────────────────────────────────────────

def save_to_csv(data, filename: str = "data/output.csv") -> pd.DataFrame:
    """
    Save data to CSV.
    Accepts: list of tuples/dicts, plain dict, or DataFrame.
    Returns the saved DataFrame.
    """
    os.makedirs(os.path.dirname(filename) if os.path.dirname(filename) else ".", exist_ok=True)

    if isinstance(data, pd.DataFrame):
        df = data
    elif isinstance(data, list):
        df = pd.DataFrame(data)
    elif isinstance(data, dict):
        df = pd.DataFrame(data.items(), columns=["Keyword", "Frequency"])
        df = df.sort_values("Frequency", ascending=False)
    else:
        df = pd.DataFrame(data)

    df.to_csv(filename, index=False)
    return df


def load_csv(filename: str) -> pd.DataFrame:
    """Load a CSV file. Returns empty DataFrame if not found."""
    try:
        return pd.read_csv(filename)
    except FileNotFoundError:
        return pd.DataFrame()


# ── Colour Helpers ─────────────────────────────────────────────────────────────

def color_severity(val: str) -> str:
    """Return hex colour for a severity level string."""
    mapping = {
        "error":   "#ef4444",
        "warning": "#f59e0b",
        "pass":    "#22c55e",
        "info":    "#3b82f6",
    }
    return mapping.get(str(val).lower().strip(), "#6b7280")


def color_da(da: int) -> str:
    """Return hex colour for a domain authority value."""
    if da >= 60: return "#22c55e"
    if da >= 30: return "#f59e0b"
    return "#ef4444"


def color_score(score: int) -> str:
    """Return hex colour for an SEO score (0–100)."""
    if score >= 70: return "#22c55e"
    if score >= 50: return "#f59e0b"
    return "#ef4444"


def color_position(position: str) -> str:
    """Return hex colour for an estimated rank position."""
    mapping = {
        "Top 3":       "#22c55e",
        "Top 10":      "#3b82f6",
        "Top 30":      "#f59e0b",
        "Not Ranking": "#ef4444",
    }
    return mapping.get(position, "#6b7280")


# ── Formatting Helpers ─────────────────────────────────────────────────────────

def format_number(n) -> str:
    """Format large numbers with K / M suffix."""
    try:
        n = int(n)
        if n >= 1_000_000: return f"{n/1_000_000:.1f}M"
        if n >= 1_000:     return f"{n/1_000:.1f}K"
        return str(n)
    except Exception:
        return str(n)


def truncate(text: str, max_len: int = 60) -> str:
    """Truncate text to max_len with ellipsis."""
    if not text:
        return ""
    return text[:max_len] + "…" if len(text) > max_len else text


def clean_url(url: str) -> str:
    """Ensure URL has https:// scheme."""
    url = url.strip()
    if url and not url.startswith(("http://", "https://")):
        url = "https://" + url
    return url


def extract_domain(url: str) -> str:
    """Extract bare domain from URL."""
    from urllib.parse import urlparse
    try:
        parsed = urlparse(url if url.startswith("http") else "https://" + url)
        return parsed.netloc or url
    except Exception:
        return url


def timestamp_str() -> str:
    """Return current timestamp as formatted string."""
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def slugify(text: str) -> str:
    """Convert text to URL-friendly slug."""
    text = text.lower().strip()
    text = re.sub(r"[^\w\s-]", "", text)
    text = re.sub(r"[\s_-]+", "-", text)
    return text.strip("-")


# ── PDF Report Generator ───────────────────────────────────────────────────────

def export_pdf_report(sections: dict, filename: str = "data/rankpilot_report.pdf") -> str:
    """
    Build a full branded PDF report from a sections dict.

    Parameters
    ----------
    sections : dict
        Keys = section titles (str)
        Values = content (str or pd.DataFrame)
    filename : str
        Output path for the PDF

    Returns
    -------
    str : file path if successful, empty string on failure
    """
    try:
        from reportlab.lib.pagesizes   import A4
        from reportlab.lib.styles      import getSampleStyleSheet, ParagraphStyle
        from reportlab.lib.units       import cm
        from reportlab.lib             import colors
        from reportlab.lib.enums       import TA_LEFT, TA_CENTER, TA_RIGHT
        from reportlab.platypus        import (
            SimpleDocTemplate, Paragraph, Spacer,
            Table, TableStyle, HRFlowable, PageBreak,
            KeepTogether,
        )

        os.makedirs(os.path.dirname(filename) if os.path.dirname(filename) else ".", exist_ok=True)

        doc = SimpleDocTemplate(
            filename,
            pagesize=A4,
            topMargin=2*cm, bottomMargin=2*cm,
            leftMargin=2*cm, rightMargin=2*cm,
        )

        # ── Colour Palette ─────────────────────────────────────────────────────
        C_PURPLE = colors.HexColor("#7c3aed")
        C_PURPLE2= colors.HexColor("#4f46e5")
        C_DARK   = colors.HexColor("#0b0f1a")
        C_CARD   = colors.HexColor("#111827")
        C_TEXT   = colors.HexColor("#e2e8f0")
        C_MUTED  = colors.HexColor("#6b7280")
        C_GREEN  = colors.HexColor("#22c55e")
        C_YELLOW = colors.HexColor("#f59e0b")
        C_RED    = colors.HexColor("#ef4444")
        C_WHITE  = colors.white

        # ── Styles ─────────────────────────────────────────────────────────────
        styles = getSampleStyleSheet()

        title_style = ParagraphStyle(
            "rp_title",
            parent=styles["Title"],
            fontSize=28,
            textColor=C_PURPLE,
            spaceAfter=4,
            alignment=TA_CENTER,
            fontName="Helvetica-Bold",
        )
        sub_style = ParagraphStyle(
            "rp_sub",
            parent=styles["Normal"],
            fontSize=11,
            textColor=C_MUTED,
            spaceAfter=6,
            alignment=TA_CENTER,
        )
        meta_style = ParagraphStyle(
            "rp_meta",
            parent=styles["Normal"],
            fontSize=9,
            textColor=C_MUTED,
            alignment=TA_CENTER,
            spaceAfter=20,
        )
        h2_style = ParagraphStyle(
            "rp_h2",
            parent=styles["Heading2"],
            fontSize=15,
            textColor=C_PURPLE,
            spaceBefore=16,
            spaceAfter=6,
            fontName="Helvetica-Bold",
        )
        h3_style = ParagraphStyle(
            "rp_h3",
            parent=styles["Heading3"],
            fontSize=11,
            textColor=C_PURPLE2,
            spaceBefore=10,
            spaceAfter=4,
            fontName="Helvetica-Bold",
        )
        body_style = ParagraphStyle(
            "rp_body",
            parent=styles["Normal"],
            fontSize=9.5,
            leading=15,
            textColor=colors.HexColor("#333333"),
            spaceAfter=6,
        )
        footer_style = ParagraphStyle(
            "rp_footer",
            parent=styles["Normal"],
            fontSize=8,
            textColor=C_MUTED,
            alignment=TA_CENTER,
        )

        story = []

        # ── Cover Page ─────────────────────────────────────────────────────────
        story.append(Spacer(1, 1.5*cm))
        story.append(Paragraph("🚀 RankPilot", title_style))
        story.append(Paragraph("SEO Intelligence Report", sub_style))
        story.append(Paragraph(
            f"Generated: {datetime.now().strftime('%B %d, %Y  %H:%M')}",
            meta_style
        ))
        story.append(HRFlowable(
            width="100%", thickness=1.5,
            color=C_PURPLE, spaceAfter=20
        ))

        # ── Sections ───────────────────────────────────────────────────────────
        for section_title, content in sections.items():
            story.append(Paragraph(section_title, h2_style))
            story.append(HRFlowable(
                width="100%", thickness=0.5,
                color=colors.HexColor("#e5e7eb"), spaceAfter=8
            ))

            if isinstance(content, pd.DataFrame):
                if content.empty:
                    story.append(Paragraph("No data available.", body_style))
                else:
                    # Cap rows for PDF readability
                    df_pdf  = content.head(25)
                    # Clean column names
                    col_names = [str(c).replace("_", " ").title() for c in df_pdf.columns]

                    # Build table data
                    table_data = [col_names]
                    for _, row in df_pdf.iterrows():
                        table_data.append([
                            str(v)[:40] + ("…" if len(str(v)) > 40 else "")
                            for v in row.values
                        ])

                    col_width = (A4[0] - 4*cm) / max(len(col_names), 1)
                    tbl = Table(
                        table_data,
                        colWidths=[col_width] * len(col_names),
                        repeatRows=1,
                    )
                    tbl.setStyle(TableStyle([
                        # Header
                        ("BACKGROUND",    (0, 0), (-1,  0), C_PURPLE),
                        ("TEXTCOLOR",     (0, 0), (-1,  0), C_WHITE),
                        ("FONTNAME",      (0, 0), (-1,  0), "Helvetica-Bold"),
                        ("FONTSIZE",      (0, 0), (-1,  0), 8),
                        ("ALIGN",         (0, 0), (-1,  0), "CENTER"),
                        ("TOPPADDING",    (0, 0), (-1,  0), 6),
                        ("BOTTOMPADDING", (0, 0), (-1,  0), 6),
                        # Body rows
                        ("FONTSIZE",      (0, 1), (-1, -1), 8),
                        ("ROWBACKGROUNDS",(0, 1), (-1, -1),
                         [colors.white, colors.HexColor("#f9fafb")]),
                        ("TEXTCOLOR",     (0, 1), (-1, -1), colors.HexColor("#374151")),
                        ("TOPPADDING",    (0, 1), (-1, -1), 5),
                        ("BOTTOMPADDING", (0, 1), (-1, -1), 5),
                        ("LEFTPADDING",   (0, 0), (-1, -1), 6),
                        ("RIGHTPADDING",  (0, 0), (-1, -1), 6),
                        # Grid
                        ("GRID",          (0, 0), (-1, -1), 0.3,
                         colors.HexColor("#e5e7eb")),
                        ("BOX",           (0, 0), (-1, -1), 0.5, C_PURPLE),
                    ]))
                    story.append(tbl)
                    story.append(Paragraph(
                        f"Showing {len(df_pdf)} of {len(content)} rows",
                        ParagraphStyle("note", parent=styles["Normal"],
                                       fontSize=7, textColor=C_MUTED,
                                       spaceAfter=8)
                    ))

            elif isinstance(content, str):
                # Multi-line string support
                for line in content.split("\n"):
                    line = line.strip()
                    if line:
                        story.append(Paragraph(line, body_style))

            story.append(Spacer(1, 0.4*cm))

        # ── Footer ─────────────────────────────────────────────────────────────
        story.append(Spacer(1, 1*cm))
        story.append(HRFlowable(
            width="100%", thickness=0.5,
            color=colors.HexColor("#e5e7eb"), spaceAfter=8
        ))
        story.append(Paragraph(
            f"© {datetime.now().year} RankPilot SEO Intelligence Platform  ·  "
            f"Final Year Project 2026  ·  "
            f"Powered by NLTK · BeautifulSoup · Streamlit",
            footer_style
        ))

        # ── Build ───────────────────────────────────────────────────────────────
        doc.build(story)
        return filename

    except ImportError:
        # ReportLab not installed
        return ""
    except Exception as e:
        print(f"PDF generation error: {e}")
        return ""


# ── SEO Helpers ────────────────────────────────────────────────────────────────

def seo_grade(score: int) -> dict:
    """Return grade, label and colour for an SEO score."""
    if score >= 90:
        return {"grade": "A", "label": "Excellent", "color": "#22c55e"}
    if score >= 80:
        return {"grade": "B", "label": "Good",      "color": "#22c55e"}
    if score >= 70:
        return {"grade": "C", "label": "Average",   "color": "#3b82f6"}
    if score >= 50:
        return {"grade": "D", "label": "Needs Work","color": "#f59e0b"}
    return     {"grade": "F", "label": "Poor",      "color": "#ef4444"}


def priority_label(level: str) -> str:
    """Return styled priority label string."""
    mapping = {
        "critical": "🔴 Critical",
        "high":     "🟠 High",
        "medium":   "🟡 Medium",
        "low":      "🟢 Low",
        "info":     "🔵 Info",
    }
    return mapping.get(level.lower(), "⚪ Unknown")