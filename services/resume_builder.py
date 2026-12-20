"""
ATS-Friendly Tailored Resume PDF Builder
Generates clean, single-column PDF resumes tailored to a specific job opening.
"""
from typing import Dict, Any, List
from fpdf import FPDF


def _pdf_safe(text: Any) -> str:
    """Normalize Unicode punctuation and strip characters unsupported by core PDF fonts."""
    if text is None:
        return ""
    s = str(text)
    replacements = {
        "\u2014": " - ",
        "\u2013": "-",
        "\u2018": "'",
        "\u2019": "'",
        "\u201c": '"',
        "\u201d": '"',
        "\u2022": "-",
        "\u2026": "...",
        "\u00a0": " ",
        "\u2192": "->",
    }
    for src, dst in replacements.items():
        s = s.replace(src, dst)
    return s.encode("latin-1", "ignore").decode("latin-1").strip()


def _add_section_header(pdf: FPDF, title: str) -> None:
    """Render a clean ATS section heading with a subtle bottom divider."""
    pdf.ln(3)
    pdf.set_font("Helvetica", "B", 11)
    pdf.set_text_color(30, 41, 59)
    pdf.cell(0, 6, _pdf_safe(title.upper()), new_x="LMARGIN", new_y="NEXT")
    y = pdf.get_y()
    pdf.set_draw_color(99, 102, 241)
    pdf.set_line_width(0.4)
    pdf.line(pdf.l_margin, y, pdf.w - pdf.r_margin, y)
    pdf.ln(2.5)


def _add_bullets(pdf: FPDF, items: List[str]) -> None:
    """Render wrapped bullet points with consistent indentation."""
    pdf.set_font("Helvetica", "", 10)
    pdf.set_text_color(30, 41, 59)
    usable_w = pdf.w - pdf.l_margin - pdf.r_margin
    for item in items:
        clean = _pdf_safe(item)
        if not clean:
            continue
        pdf.set_x(pdf.l_margin + 2)
        pdf.multi_cell(usable_w - 2, 5.2, f"- {clean}", new_x="LMARGIN", new_y="NEXT")
        pdf.ln(0.8)


def build_tailored_resume_pdf(
    candidate_profile: Dict[str, Any],
    job_details: Dict[str, Any],
    tailored_data: Dict[str, Any]
) -> bytes:
    """
    Build a complete ATS-friendly PDF resume tailored to a specific job opening.
    """
    pdf = FPDF(format="A4")
    pdf.set_margins(15, 14, 15)
    pdf.set_auto_page_break(auto=True, margin=14)
    pdf.add_page()

    # Header: Name & Target Role
    full_name = _pdf_safe(candidate_profile.get("full_name") or "Candidate")
    target_role = _pdf_safe(job_details.get("title") or candidate_profile.get("primary_role") or "Software Professional")

    pdf.set_font("Helvetica", "B", 18)
    pdf.set_text_color(15, 23, 42)
    pdf.cell(0, 8, full_name, new_x="LMARGIN", new_y="NEXT")

    pdf.set_font("Helvetica", "B", 11)
    pdf.set_text_color(79, 70, 229)
    pdf.cell(0, 6, target_role, new_x="LMARGIN", new_y="NEXT")

    # Contact line
    contact_parts = [
        candidate_profile.get("email"),
        candidate_profile.get("phone"),
        candidate_profile.get("linkedin_url"),
        candidate_profile.get("portfolio_url"),
    ]
    contact_line = " | ".join(_pdf_safe(p) for p in contact_parts if _pdf_safe(p))
    if contact_line:
        pdf.set_font("Helvetica", "", 9.2)
        pdf.set_text_color(71, 85, 105)
        pdf.multi_cell(0, 4.8, contact_line, new_x="LMARGIN", new_y="NEXT")

    # 1. Professional Summary
    summary = tailored_data.get("tailored_summary") or candidate_profile.get("summary") or ""
    if _pdf_safe(summary):
        _add_section_header(pdf, "Professional Summary")
        pdf.set_font("Helvetica", "", 10)
        pdf.set_text_color(30, 41, 59)
        pdf.multi_cell(0, 5.2, _pdf_safe(summary), new_x="LMARGIN", new_y="NEXT")

    # 2. Core Technical Skills (JD priority keywords first, deduplicated)
    seen = set()
    ordered_skills: List[str] = []
    for s in (tailored_data.get("priority_keywords", []) + candidate_profile.get("technical_skills", [])):
        clean_s = _pdf_safe(s)
        if clean_s and clean_s.lower() not in seen:
            seen.add(clean_s.lower())
            ordered_skills.append(clean_s)

    if ordered_skills:
        _add_section_header(pdf, "Core Technical Skills")
        pdf.set_font("Helvetica", "", 10)
        pdf.set_text_color(30, 41, 59)
        pdf.multi_cell(0, 5.2, ", ".join(ordered_skills[:24]), new_x="LMARGIN", new_y="NEXT")

    # 3. Tailored Experience & Impact Highlights
    bullets = tailored_data.get("tailored_bullets") or []
    if bullets:
        company = _pdf_safe(job_details.get("company") or "Target Role")
        _add_section_header(pdf, f"Relevant Impact Highlights (Tailored for {company})")
        _add_bullets(pdf, bullets)

    # 4. Notable Achievements (if distinct from tailored bullets)
    bullet_set = {_pdf_safe(b).lower() for b in bullets}
    achievements = [
        a for a in candidate_profile.get("notable_achievements", [])
        if _pdf_safe(a) and _pdf_safe(a).lower() not in bullet_set
    ]
    if achievements:
        _add_section_header(pdf, "Key Achievements")
        _add_bullets(pdf, achievements[:4])

    # 5. Domain Expertise & Soft Skills
    domains = [_pdf_safe(d) for d in candidate_profile.get("domain_expertise", []) if _pdf_safe(d)]
    if domains:
        _add_section_header(pdf, "Domain Expertise")
        pdf.set_font("Helvetica", "", 10)
        pdf.set_text_color(30, 41, 59)
        pdf.multi_cell(0, 5.2, ", ".join(domains[:8]), new_x="LMARGIN", new_y="NEXT")

    # 6. Education
    education = [_pdf_safe(e) for e in candidate_profile.get("education", []) if _pdf_safe(e)]
    if education:
        _add_section_header(pdf, "Education")
        _add_bullets(pdf, education)

    return bytes(pdf.output())

