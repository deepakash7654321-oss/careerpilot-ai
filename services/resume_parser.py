"""
Resume Ingestion & Text Extraction Service
Supports PDF and DOCX files with robust fallback cleaning.
"""
import io
import re
from typing import Dict, Any, Tuple
import pypdf
import docx


def clean_extracted_text(text: str) -> str:
    """Clean and normalize extracted resume text."""
    if not text:
        return ""
    # Normalize line endings
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    # Replace weird unicode whitespace
    text = re.sub(r"[\xa0\u200b\u200e\u200f]", " ", text)
    # Remove multiple sequential spaces
    text = re.sub(r"[ \t]+", " ", text)
    # Collapse excessive line breaks (more than 2 into 2)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def extract_text_from_pdf(file_bytes: bytes) -> Tuple[str, int]:
    """
    Extract raw text from a PDF file using pypdf.
    Returns (cleaned_text, page_count).
    """
    stream = io.BytesIO(file_bytes)
    reader = pypdf.PdfReader(stream)
    page_count = len(reader.pages)
    
    extracted_pages = []
    for idx, page in enumerate(reader.pages):
        page_text = page.extract_text() or ""
        extracted_pages.append(page_text)
    
    combined_text = "\n\n".join(extracted_pages)
    return clean_extracted_text(combined_text), page_count


def extract_text_from_docx(file_bytes: bytes) -> Tuple[str, int]:
    """
    Extract raw text from a DOCX file using python-docx.
    Returns (cleaned_text, paragraph_count).
    """
    stream = io.BytesIO(file_bytes)
    doc = docx.Document(stream)
    
    paragraphs = [p.text for p in doc.paragraphs if p.text.strip()]
    
    # Also extract any text from tables
    for table in doc.tables:
        for row in table.rows:
            row_text = [cell.text.strip() for cell in row.cells if cell.text.strip()]
            if row_text:
                paragraphs.append(" | ".join(row_text))
                
    combined_text = "\n".join(paragraphs)
    return clean_extracted_text(combined_text), len(paragraphs)


def parse_resume_file(uploaded_file) -> Dict[str, Any]:
    """
    Dispatcher function to ingest uploaded Streamlit file (PDF or DOCX).
    Returns structured ingestion result.
    """
    try:
        filename = uploaded_file.name
        file_bytes = uploaded_file.read()
        file_size_kb = len(file_bytes) / 1024.0
        
        lower_name = filename.lower()
        if lower_name.endswith(".pdf"):
            text, count = extract_text_from_pdf(file_bytes)
            file_type = "PDF"
            meta_label = f"{count} Page{'s' if count != 1 else ''}"
        elif lower_name.endswith(".docx") or lower_name.endswith(".doc"):
            text, count = extract_text_from_docx(file_bytes)
            file_type = "DOCX"
            meta_label = f"{count} Paragraphs/Blocks"
        else:
            # Try as utf-8 text
            text = clean_extracted_text(file_bytes.decode("utf-8", errors="ignore"))
            file_type = "TXT"
            meta_label = f"{len(text.splitlines())} Lines"
            
        words = len(text.split())
        chars = len(text)
        
        if not text.strip():
            return {
                "success": False,
                "error": "The uploaded file appears to be empty or contains scanned images without extractable text.",
                "raw_text": "",
                "filename": filename
            }
            
        return {
            "success": True,
            "filename": filename,
            "file_type": file_type,
            "file_size_kb": round(file_size_kb, 1),
            "meta_label": meta_label,
            "word_count": words,
            "char_count": chars,
            "raw_text": text
        }
    except Exception as e:
        return {
            "success": False,
            "error": f"Failed to extract document contents: {str(e)}",
            "raw_text": "",
            "filename": getattr(uploaded_file, "name", "unknown")
        }


def extract_resume_local_fallback(raw_text: str) -> Dict[str, Any]:
    """
    Zero-API-key instant resume intelligence extractor using pattern matching
    across Tech, Marketing, Finance, HR, Sales, Design, and Student/Intern profiles.
    """
    text = raw_text or ""
    text_lower = text.lower()
    lines = [ln.strip() for ln in text.splitlines() if ln.strip()]

    # Contact info
    email_m = re.search(r"[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}", text)
    phone_m = re.search(r"(\+?\d[\d\s\-()]{8,16}\d)", text)
    linkedin_m = re.search(r"https?://(?:www\.)?linkedin\.com/in/[A-Za-z0-9_-]+/?", text, re.I)
    github_m = re.search(r"https?://(?:www\.)?github\.com/[A-Za-z0-9_-]+/?", text, re.I)

    # Candidate name heuristic: first short non-email/non-url line
    full_name = "Candidate"
    for ln in lines[:5]:
        if "@" not in ln and "http" not in ln.lower() and len(ln.split()) <= 5 and len(ln) <= 45:
            clean_name = re.sub(r"[^A-Za-z.\s-]", "", ln).strip()
            if len(clean_name) >= 2:
                full_name = clean_name
                break

    # Experience years heuristic
    exp_years = 1.0
    exp_m = re.search(r"(\d+(?:\.\d+)?)\+?\s*(?:years?|yrs?)\s*(?:of)?\s*(?:experience|exp)?", text_lower)
    if exp_m:
        try:
            exp_years = min(30.0, float(exp_m.group(1)))
        except Exception:
            pass
    elif any(k in text_lower for k in ["intern", "internship", "fresher", "b.tech", "bachelor", "student", "expected 202"]):
        exp_years = 0.5

    # Multi-domain skills catalog
    skill_catalog = [
        # Tech & AI
        "Python", "JavaScript", "TypeScript", "React", "Next.js", "Node.js", "FastAPI", "Django",
        "Java", "C++", "Go", "SQL", "PostgreSQL", "MongoDB", "Redis", "Docker", "Kubernetes",
        "AWS", "GCP", "Azure", "Git", "CI/CD", "REST APIs", "GraphQL", "TailwindCSS", "HTML", "CSS",
        "Machine Learning", "Deep Learning", "LangChain", "OpenAI", "Groq", "LLM", "NLP", "PyTorch",
        "TensorFlow", "Pandas", "NumPy", "Power BI", "Tableau", "Excel",
        # Marketing & Content
        "SEO", "SEM", "Google Ads", "Meta Ads", "Google Analytics", "Social Media Management",
        "Content Marketing", "Copywriting", "Email Marketing", "HubSpot", "Canva", "CRO",
        "Brand Positioning", "Paid Social", "Marketing Automation", "Storytelling", "PR",
        # Product, Design, Sales, HR, Finance
        "Product Strategy", "Roadmapping", "Jira", "Figma", "Adobe Creative Suite", "UI/UX",
        "Salesforce", "CRM", "B2B Sales", "Business Development", "Account Management",
        "Recruiting", "Talent Acquisition", "HRIS", "Financial Modeling", "Accounting", "Tally"
    ]
    found_skills = []
    for sk in skill_catalog:
        pattern = r"(?<!\w)" + re.escape(sk.lower()) + r"(?!\w)"
        if re.search(pattern, text_lower):
            found_skills.append(sk)

    # Infer primary role & target titles from domain signals
    is_intern = any(k in text_lower[:800] for k in ["intern", "internship", "fresher", "student"])
    marketing_hits = sum(1 for s in ["SEO", "SEM", "Google Ads", "Social Media Management", "Content Marketing", "Copywriting", "Brand Positioning", "HubSpot"] if s in found_skills)
    tech_hits = sum(1 for s in ["Python", "JavaScript", "TypeScript", "React", "Java", "FastAPI", "Node.js", "SQL", "AWS", "Docker"] if s in found_skills)
    data_hits = sum(1 for s in ["SQL", "Power BI", "Tableau", "Pandas", "Machine Learning", "Excel", "Python"] if s in found_skills)
    sales_hits = sum(1 for s in ["Salesforce", "B2B Sales", "Business Development", "CRM", "Account Management"] if s in found_skills)
    hr_hits = sum(1 for s in ["Recruiting", "Talent Acquisition", "HRIS"] if s in found_skills)

    if marketing_hits >= 2:
        primary_role = "Marketing Intern" if is_intern else "Marketing Specialist & Brand Strategist"
        target_titles = ["Marketing Specialist", "Digital Marketing Manager", "Brand Strategist", "Growth Marketer"]
        domains = ["Digital Marketing", "Brand & Content Strategy"]
    elif data_hits >= 3 and tech_hits <= 3:
        primary_role = "Data Analyst Intern" if is_intern else "Data & Analytics Specialist"
        target_titles = ["Data Analyst", "Business Analyst", "BI Analyst"]
        domains = ["Data Analytics", "Business Intelligence"]
    elif sales_hits >= 2:
        primary_role = "Business Development Associate" if is_intern else "Account & Business Development Manager"
        target_titles = ["Business Development Manager", "Account Executive", "Sales Specialist"]
        domains = ["B2B Sales", "Partnerships & Growth"]
    elif hr_hits >= 1:
        primary_role = "HR & Talent Acquisition Specialist"
        target_titles = ["HR Specialist", "Talent Acquisition", "People Operations"]
        domains = ["Human Resources", "Talent Acquisition"]
    elif tech_hits >= 1:
        primary_role = "Software Engineering Intern" if is_intern else "Full-Stack Software Engineer"
        target_titles = ["Software Engineering Intern", "Full Stack Developer", "Backend Developer"] if is_intern else ["Full Stack Engineer", "Software Engineer", "Backend Engineer"]
        domains = ["Software Engineering", "Web & Cloud Systems"]
    else:
        primary_role = lines[1][:60] if len(lines) > 1 else "Associate Specialist"
        target_titles = [primary_role]
        domains = ["General Operations"]

    edu_lines = [ln for ln in lines if any(k in ln.lower() for k in ["b.tech", "b.e", "b.sc", "m.tech", "mba", "bachelor", "master", "university", "college", "institute"])][:3]

    return {
        "full_name": full_name,
        "email": email_m.group(0) if email_m else "",
        "phone": phone_m.group(1).strip() if phone_m else "",
        "linkedin_url": linkedin_m.group(0) if linkedin_m else "",
        "portfolio_url": github_m.group(0) if github_m else "",
        "primary_role": primary_role,
        "target_titles": target_titles,
        "total_experience_years": exp_years,
        "summary": " ".join(lines[1:4])[:280] if len(lines) > 1 else text[:280],
        "technical_skills": found_skills[:25] if found_skills else ["Communication", "Problem Solving"],
        "soft_skills": ["Communication", "Problem Solving", "Collaboration"],
        "domain_expertise": domains,
        "education": edu_lines,
        "notable_achievements": [ln for ln in lines if ln.startswith(("-", "•", "*"))][:3],
        "extraction_mode": "local_instant"
    }
