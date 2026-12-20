"""
Verification test script for CareerPilot AI services and pipelines.
"""
import sys
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")
from config import SAMPLE_PROFILES, GROQ_MODELS
from services.resume_parser import clean_extracted_text, parse_resume_file
from services.resume_builder import build_tailored_resume_pdf
from services.job_fetcher import discover_jobs, get_curated_fallback_jobs
from services.groq_agent import (
    validate_groq_key,
    generate_heuristic_match,
    tailor_resume_for_job,
    evaluate_mock_answer,
)
from utils.ui_components import render_match_score_badge, render_skill_pills, create_radar_chart, create_score_gauge
import io

class MockFile:
    def __init__(self, name, content_bytes):
        self.name = name
        self._bytes = content_bytes
    def read(self):
        return self._bytes

def test_resume_parser():
    print("Testing Resume Parser...")
    sample_text = "  Alex Vance   \n\n\nSoftware Engineer \r\n Python, React, AWS   "
    cleaned = clean_extracted_text(sample_text)
    assert "Alex Vance" in cleaned
    assert "Python, React, AWS" in cleaned
    
    # Test file dispatcher
    mock = MockFile("test_resume.txt", sample_text.encode("utf-8"))
    res = parse_resume_file(mock)
    assert res["success"] is True
    assert res["file_type"] == "TXT"
    assert "Alex Vance" in res["raw_text"]
    print("✓ Resume parser text cleaning and ingestion dispatcher passed.")


def test_job_discovery():
    print("Testing Job Discovery Pipeline...")
    jobs = discover_jobs(search_query="Full Stack Engineer", limit=5)
    assert len(jobs) > 0, "Should return at least one job"
    sample = jobs[0]
    required_keys = ["id", "title", "company", "location", "description", "apply_url"]
    for k in required_keys:
        assert k in sample, f"Missing key {k} in job listing"
    print(f"✓ Job discovery passed. Found {len(jobs)} jobs. Top job: '{sample['title']}' at '{sample['company']}'")


def test_groq_key_validation():
    print("Testing Groq Key Validation Logic...")
    is_valid, msg, models = validate_groq_key("")
    assert not is_valid, "Empty key should fail"
    
    is_valid, msg, models = validate_groq_key("short_invalid_key")
    assert not is_valid, "Short invalid key should fail"
    print("✓ Groq key safety checks passed.")


def test_heuristic_matchmaker():
    print("Testing Heuristic Fallback Matchmaker...")
    profile = SAMPLE_PROFILES["Senior Full-Stack AI Engineer"]
    curated_jobs = get_curated_fallback_jobs()
    job = curated_jobs[0]
    
    match = generate_heuristic_match(profile, job)
    assert "match_score" in match
    assert 0 <= match["match_score"] <= 100
    assert "fit_reasons" in match
    assert "skill_gaps" in match
    assert "tailored_outreach_pitch" in match
    print(f"✓ Matchmaker passed. Sample score: {match['match_score']}%, fit reasons: {len(match['fit_reasons'])}")

    tailored = tailor_resume_for_job("", profile, job, match_data=match)
    assert "tailored_summary" in tailored and tailored["tailored_summary"]
    assert len(tailored.get("tailored_bullets", [])) > 0
    print("✓ Resume tailoring fallback passed.")

    pdf_bytes = build_tailored_resume_pdf(profile, job, tailored)
    assert pdf_bytes.startswith(b"%PDF-"), "Generated output must be a valid PDF"
    assert len(pdf_bytes) > 500
    print(f"✓ Tailored PDF resume builder passed ({len(pdf_bytes)} bytes).")

    mock_fb = evaluate_mock_answer(
        "",
        "Walk me through a project where you scaled an API.",
        "I built a FastAPI backend with Redis caching that reduced p95 latency by 40 percent.",
        job,
    )
    assert 1 <= mock_fb.get("score", 0) <= 10
    assert len(mock_fb.get("improvements", [])) > 0
    print("✓ Mock interview evaluator fallback passed.")


def test_ui_components():
    print("Testing UI Components & Visualizations...")
    badge_html = render_match_score_badge(88)
    assert "88%" in badge_html
    assert "High Match" in badge_html
    
    pills_html = render_skill_pills(["Python", "React", "Docker"])
    assert "Python" in pills_html
    
    gauge = create_score_gauge(85)
    assert gauge is not None
    
    radar = create_radar_chart(["Python", "FastAPI"], {"Python": 5, "React": 3})
    assert radar is not None
    print("✓ UI components and Plotly charts created successfully.")


if __name__ == "__main__":
    print("\n" + "="*50)
    print("RUNNING CAREERPILOT AI INTEGRITY SUITE")
    print("="*50 + "\n")
    test_resume_parser()
    test_job_discovery()
    test_groq_key_validation()
    test_heuristic_matchmaker()
    test_ui_components()
    print("\n" + "="*50)
    print("ALL TESTS PASSED WITH ZERO ERRORS!")
    print("="*50 + "\n")
