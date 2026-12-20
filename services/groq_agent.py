"""
Groq LLM Client & AI Agent Service
Robust, dynamic model discovery, auto-fallback, and structured extraction.
Compatible with all current Groq models (Llama 4, OpenAI GPT-OSS, Qwen).
"""
import re
import json
import time
from typing import Dict, Any, Tuple, List, Optional
import groq
from config import DEFAULT_MODEL, GROQ_MODELS, SCORE_HIGH_THRESHOLD, SCORE_MODERATE_THRESHOLD


def get_groq_client(api_key: str) -> groq.Groq:
    """Create and return Groq client."""
    if not api_key:
        raise ValueError("Groq API key cannot be empty.")
    return groq.Groq(api_key=api_key.strip())


def extract_json_from_text(text: str) -> Dict[str, Any]:
    """
    Robust JSON extractor from LLM text responses, handling markdown code blocks
    or conversational text wrapping the JSON object.
    """
    if not text:
        raise ValueError("Empty response from LLM.")
    
    # 1. Try direct parse
    clean = text.strip()
    try:
        return json.loads(clean)
    except Exception:
        pass

    # 2. Extract from ```json ... ``` blocks
    block_match = re.search(r"```(?:json)?\s*(\{.*?\})\s*```", clean, re.DOTALL)
    if block_match:
        try:
            return json.loads(block_match.group(1))
        except Exception:
            pass

    # 3. Extract between first { and last }
    start = clean.find("{")
    end = clean.rfind("}")
    if start != -1 and end != -1 and end > start:
        return json.loads(clean[start:end+1])

    raise ValueError(f"Could not locate valid JSON in response: {text[:200]}...")


def get_account_active_models(client: groq.Groq) -> List[str]:
    """
    Query Groq API to retrieve active text models accessible to this account.
    Excludes audio/guard models and ranks instruct/chat models by priority.
    """
    try:
        model_list = client.models.list()
        chat_models = []
        for m in model_list.data:
            mid = m.id
            ml = mid.lower()
            if not any(k in ml for k in ["whisper", "tts", "guard", "safeguard", "embed"]):
                chat_models.append(mid)

        # Priority ranking: prefer flagship models
        def priority_score(name: str) -> int:
            nl = name.lower()
            if "scout" in nl or "maverick" in nl or "llama-4" in nl:
                return 0
            if "120b" in nl or "70b" in nl:
                return 1
            if "32b" in nl or "27b" in nl or "qwen3" in nl:
                return 2
            if "20b" in nl or "17b" in nl or "8b" in nl or "9b" in nl:
                return 3
            if "llama" in nl:
                return 4
            if "qwen" in nl:
                return 5
            return 6

        chat_models.sort(key=priority_score)
        return chat_models if chat_models else [m.id for m in model_list.data]
    except Exception:
        # Fallback to configured defaults if network glitch
        return list(GROQ_MODELS.keys())


def validate_groq_key(api_key: str) -> Tuple[bool, str, List[str]]:
    """
    Validate the Groq API key by querying client.models.list() directly.
    Returns (is_valid, message, available_models).
    """
    if not api_key or not api_key.strip():
        return False, "API key cannot be empty.", []
    
    clean_key = api_key.strip()
    if not (clean_key.startswith("gsk_") or len(clean_key) > 20):
        return False, "Invalid format. Groq API keys typically begin with 'gsk_'.", []

    start_time = time.time()
    try:
        client = groq.Groq(api_key=clean_key)
        chat_models = get_account_active_models(client)
        latency = int((time.time() - start_time) * 1000)

        if not chat_models:
            return False, "Connected to Groq, but no chat models found on this account.", []

        return True, f"Key verified! {len(chat_models)} active models accessible ({latency}ms)", chat_models
    except groq.AuthenticationError:
        return False, "Authentication failed: Invalid Groq API key. Check console.groq.com/keys.", []
    except groq.RateLimitError:
        return False, "Rate limit reached on your Groq key. Please wait a moment.", []
    except Exception as e:
        return False, f"Validation error: {str(e)}", []


def call_groq_chat_completion(
    client: groq.Groq,
    messages: List[Dict[str, str]],
    requested_model: str,
    response_format: Optional[Dict[str, str]] = None,
    temperature: float = 0.15,
    max_tokens: int = 2200
) -> Tuple[Any, str]:
    """
    Execute chat completion with dynamic account-model discovery and automatic fallbacks.
    Guarantees that a valid model is chosen even if the user requested a deprecated model.
    """
    # 1. Fetch live active models on this user's account
    account_models = get_account_active_models(client)
    
    # 2. Build candidate list: requested_model if in account_models, then other active models
    candidates = []
    if requested_model in account_models:
        candidates.append(requested_model)
    
    for m in account_models:
        if m not in candidates:
            candidates.append(m)

    # 3. If account_models was empty, fallback to configured list
    if not candidates:
        candidates = list(GROQ_MODELS.keys())

    last_error = None
    rate_limit_hits = 0
    for model_name in candidates:
        # Try first with requested response_format
        for use_format in [response_format, None]:
            try:
                kwargs: Dict[str, Any] = {
                    "model": model_name,
                    "messages": messages,
                    "temperature": temperature,
                    "max_tokens": max_tokens
                }
                if use_format:
                    kwargs["response_format"] = use_format

                resp = client.chat.completions.create(**kwargs)
                return resp, model_name
            except groq.NotFoundError:
                # Model doesn't exist on this account; break to next model candidate
                break
            except Exception as e:
                err_str = str(e).lower()
                # Fail fast on auth errors or oversized payloads — retrying 10+ models won't help
                if any(k in err_str for k in ["401", "403", "invalid api", "unauthorized", "authentication", "413", "too large"]):
                    raise e
                # On rate/quota limits, allow at most 1 fallback model before raising
                if any(k in err_str for k in ["429", "rate_limit", "rate limit", "quota"]):
                    rate_limit_hits += 1
                    last_error = e
                    if rate_limit_hits >= 2:
                        raise e
                    break
                # Check for model not found / deprecated
                if "model_not_found" in err_str or "does not exist" in err_str or "404" in err_str:
                    break
                # Check for json_object response_format not supported
                if "response_format" in err_str and use_format is not None:
                    # Retry this same model without response_format
                    continue
                last_error = e
                break

    if last_error:
        raise last_error
    raise RuntimeError("No compatible active model could be reached on your Groq Cloud account.")


def extract_resume_intelligence(
    api_key: str, 
    resume_text: str, 
    model: str = DEFAULT_MODEL
) -> Dict[str, Any]:
    """
    Parse unstructured resume text into a structured Candidate Profile
    using Groq LLM with multi-model fallback and resilient JSON extraction.
    """
    client = get_groq_client(api_key)
    
    system_prompt = """You are an elite Talent Intelligence & Technical Career AI Agent.
Your task is to analyze the provided raw resume text and extract high-fidelity structured candidate intelligence.

You must respond ONLY with a valid JSON object matching the following exact schema:
{
  "full_name": "Full name of candidate or 'Candidate'",
  "email": "Email address or ''",
  "phone": "Phone number or ''",
  "linkedin_url": "LinkedIn profile URL or ''",
  "portfolio_url": "Portfolio / GitHub URL or ''",
  "primary_role": "Core specialized title (e.g. 'Senior Full-Stack Engineer', 'Data Scientist')",
  "target_titles": ["3 to 5 realistic target titles the candidate is qualified for"],
  "total_experience_years": 5.0,
  "summary": "2-3 sentences highlighting core value proposition, tech strengths, and leadership/scale experience",
  "technical_skills": ["List of distinct technical skills: programming languages, frameworks, libraries, databases, cloud, DevOps, AI tools"],
  "soft_skills": ["List of distinct soft skills and work styles"],
  "domain_expertise": ["List of industry domains (e.g. Fintech, E-commerce, GenAI, HealthTech, B2B SaaS)"],
  "education": ["Concise list of degrees, institutions, and years if present"],
  "notable_achievements": ["3-4 bullet points summarizing standout achievements with metrics if available"]
}

Guidelines:
- Normalize skill names (e.g. use 'React', 'TypeScript', 'PostgreSQL', 'Docker', 'FastAPI', 'AWS').
- Extract realistic total years of experience as a floating-point number.
- Ensure all technical skills are clean, atomic strings without duplicates.
- If certain contact details are absent, return empty string.
"""

    try:
        response, used_model = call_groq_chat_completion(
            client=client,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": f"Extract structured profile intelligence from this resume:\n\n{resume_text[:8000]}"}
            ],
            requested_model=model,
            response_format={"type": "json_object"},
            temperature=0.1,
            max_tokens=1500
        )
        
        content = response.choices[0].message.content
        data = extract_json_from_text(content)
        
        # Ensure default fallbacks for critical keys
        data.setdefault("full_name", "Candidate")
        data.setdefault("primary_role", "Software Professional")
        data.setdefault("target_titles", ["Software Engineer"])
        data.setdefault("total_experience_years", 3.0)
        data.setdefault("technical_skills", [])
        data.setdefault("soft_skills", [])
        data.setdefault("domain_expertise", [])
        data.setdefault("education", [])
        data.setdefault("notable_achievements", [])
        data.setdefault("summary", "")
        
        return {
            "success": True,
            "data": data,
            "model_used": used_model
        }
    except Exception as e:
        return {
            "success": False,
            "error": f"Groq extraction failed: {str(e)}"
        }


def match_resume_to_job(
    api_key: str,
    candidate_profile: Dict[str, Any],
    job_details: Dict[str, Any],
    model: str = DEFAULT_MODEL
) -> Dict[str, Any]:
    """
    Perform deep gap analysis and deterministic matchmaking between a candidate profile
    and a specific job listing using Groq LLM with fallback support.
    """
    client = get_groq_client(api_key)
    
    system_prompt = """You are an expert AI Technical Recruiter and ATS Optimization Specialist.
Your task is to conduct an objective, deterministic matchmaking evaluation between a Candidate Profile and a Job Listing.

You must respond ONLY with a valid JSON object matching the exact schema below:
{
  "match_score": 85,
  "match_category": "High",
  "ats_compatibility_score": 88,
  "fit_reasons": [
    "Direct experience in core stack (React, FastAPI, PostgreSQL)",
    "6+ years experience aligns well with the Senior-level requirement",
    "Track record in high-throughput cloud microservices"
  ],
  "skill_gaps": [
    "GraphQL schema design (requested in job posting)",
    "Kubernetes operator maintenance"
  ],
  "matched_skills": [
    "Python", "FastAPI", "React", "Docker", "AWS", "PostgreSQL"
  ],
  "ats_keywords": [
    "Distributed Systems", "RESTful API Design", "Microservices Architecture", "Cloud Orchestration"
  ],
  "tailored_outreach_pitch": "Hi [Hiring Manager], I noticed your opening for [Job Title] at [Company]. Having engineered high-scale LLM retrieval pipelines and modern full-stack platforms with Python, FastAPI, and React, I can immediately contribute to your team's mission. Would love to connect!",
  "custom_resume_bullet_suggestions": [
    "Designed and deployed containerized microservices on AWS achieving 99.98% uptime, directly relevant to [Company]'s cloud initiatives.",
    "Integrated distributed caching with Redis and PostgreSQL, reducing query latency by 35%."
  ]
}

Scoring Rules:
- match_score: Integer between 0 and 100 based on overall alignment of skills, experience depth, domain, and role requirements.
  - >= 75: 'High' match (strong alignment with primary requirements)
  - 50 - 74: 'Moderate' match (good foundation, minor gaps)
  - < 50: 'Low' match (significant skill or domain divergence)
- ats_compatibility_score: Integer between 0 and 100 representing how well the candidate's existing keywords match ATS scanners for this job description.
- fit_reasons: 3 to 4 specific, actionable bullet points citing exact overlaps.
- skill_gaps: Genuine requirements from the job description that the candidate appears to lack or have not explicitly highlighted.
- ats_keywords: High-impact keywords from the job description that the candidate should weave into their resume.
- tailored_outreach_pitch: A crisp, professional, human-sounding 3-4 sentence message suitable for LinkedIn or email.
- custom_resume_bullet_suggestions: 2 bullet points tailored to emphasize relevant accomplishments for this job.
"""

    candidate_summary = {
        "name": candidate_profile.get("full_name"),
        "primary_role": candidate_profile.get("primary_role"),
        "years_experience": candidate_profile.get("total_experience_years"),
        "summary": candidate_profile.get("summary"),
        "technical_skills": candidate_profile.get("technical_skills", []),
        "domain_expertise": candidate_profile.get("domain_expertise", []),
        "notable_achievements": candidate_profile.get("notable_achievements", [])
    }
    
    job_summary = {
        "title": job_details.get("title"),
        "company": job_details.get("company"),
        "location": job_details.get("location"),
        "job_type": job_details.get("job_type"),
        "tags": job_details.get("tags", []),
        "description": job_details.get("description", "")[:4000]
    }

    try:
        response, used_model = call_groq_chat_completion(
            client=client,
            messages=[
                {"role": "system", "content": system_prompt},
                {
                    "role": "user", 
                    "content": f"Evaluate this candidate against the job listing:\n\nCANDIDATE:\n{json.dumps(candidate_summary, indent=2)}\n\nJOB LISTING:\n{json.dumps(job_summary, indent=2)}"
                }
            ],
            requested_model=model,
            response_format={"type": "json_object"},
            temperature=0.15,
            max_tokens=2200
        )
        
        content = response.choices[0].message.content
        data = extract_json_from_text(content)
        
        # Sanitize score boundaries
        score = int(data.get("match_score", 60))
        score = max(0, min(100, score))
        data["match_score"] = score
        
        if score >= 75:
            data["match_category"] = "High"
        elif score >= 50:
            data["match_category"] = "Moderate"
        else:
            data["match_category"] = "Low"
            
        data.setdefault("ats_compatibility_score", score)
        data.setdefault("fit_reasons", ["Relevant background in software development"])
        data.setdefault("skill_gaps", [])
        data.setdefault("matched_skills", [])
        data.setdefault("ats_keywords", [])
        data.setdefault("tailored_outreach_pitch", "")
        data.setdefault("custom_resume_bullet_suggestions", [])
        
        return {
            "success": True,
            "data": data,
            "job_id": job_details.get("id"),
            "model_used": used_model
        }
    except Exception as e:
        return {
            "success": False,
            "error": str(e),
            "job_id": job_details.get("id"),
            "data": generate_heuristic_match(candidate_profile, job_details)
        }


def generate_heuristic_match(candidate_profile: Dict[str, Any], job_details: Dict[str, Any]) -> Dict[str, Any]:
    """Fallback heuristic matcher if API limit or network glitch occurs."""
    cand_skills = set(s.lower() for s in candidate_profile.get("technical_skills", []))
    desc_text = (job_details.get("description", "") + " " + " ".join(job_details.get("tags", []))).lower()
    
    matched = [s for s in candidate_profile.get("technical_skills", []) if s.lower() in desc_text]
    overlap_count = len(matched)
    
    calculated_score = min(92, max(25, 28 + overlap_count * 7))
    category = "High" if calculated_score >= SCORE_HIGH_THRESHOLD else ("Moderate" if calculated_score >= SCORE_MODERATE_THRESHOLD else "Low")
    role_label = candidate_profile.get("primary_role") or "target domain"
    
    return {
        "match_score": calculated_score,
        "match_category": category,
        "ats_compatibility_score": max(20, calculated_score - 5),
        "fit_reasons": [
            f"Demonstrated core competence in {', '.join(matched[:3]) if matched else role_label}",
            f"Aligned with {job_details.get('title', 'target role')} experience profile"
        ],
        "skill_gaps": ["Review job description for niche platform requirements"],
        "matched_skills": matched[:8],
        "ats_keywords": [s.title() for s in matched[:5]],
        "tailored_outreach_pitch": f"Hello, I came across the {job_details.get('title')} opening at {job_details.get('company')} and noticed high overlap with my background in {candidate_profile.get('primary_role')}. I'd welcome a brief conversation regarding how I can contribute.",
        "custom_resume_bullet_suggestions": [
            f"Delivered scalable solutions aligning with {job_details.get('company', 'target company')} technology goals."
        ]
    }


def generate_custom_pitch(
    api_key: str,
    candidate_profile: Dict[str, Any],
    job_details: Dict[str, Any],
    tone: str = "Professional & Value-Driven",
    channel: str = "LinkedIn Direct Message",
    model: str = DEFAULT_MODEL
) -> str:
    """
    Generate customized high-conversion outreach pitch based on tone and channel.
    """
    client = get_groq_client(api_key)
    
    system_prompt = f"""You are an elite Executive Career Coach and Recruiter Communications Specialist.
Write an authentic, compelling outreach message from the candidate to the hiring manager or recruiter.

Channel: {channel}
Tone: {tone}

Rules:
- Never sound generic, robotic, or overly sycophantic.
- Focus directly on business impact, relevant technical achievements, and mutual value.
- Keep the length strictly appropriate for {channel}:
  - LinkedIn DM: 80 - 140 words.
  - Cold Email: 150 - 220 words with clear Subject line.
  - Cover Letter Snippet: 180 - 250 words.
- Include placeholders like [Hiring Manager Name] where appropriate.
"""

    prompt = f"""Candidate Information:
Name: {candidate_profile.get('full_name')}
Current/Target Role: {candidate_profile.get('primary_role')}
Experience: {candidate_profile.get('total_experience_years')} years
Key Strengths: {', '.join(candidate_profile.get('technical_skills', [])[:8])}
Key Achievement: {candidate_profile.get('notable_achievements', ['Scaled core software platforms'])[0] if candidate_profile.get('notable_achievements') else ''}

Target Job:
Role: {job_details.get('title')}
Company: {job_details.get('company')}
Location: {job_details.get('location')}
Job Snippet: {job_details.get('description_snippet', job_details.get('description', ''))[:500]}
"""

    try:
        response, _ = call_groq_chat_completion(
            client=client,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": prompt}
            ],
            requested_model=model,
            temperature=0.3,
            max_tokens=600
        )
        return response.choices[0].message.content.strip()
    except Exception as e:
        return f"Could not generate pitch: {str(e)}"


def generate_interview_prep(
    api_key: str,
    candidate_profile: Dict[str, Any],
    job_details: Dict[str, Any],
    model: str = DEFAULT_MODEL
) -> Dict[str, Any]:
    """
    Generate role-specific interview questions, 30s elevator pitch, and pre-apply checklist.
    Falls back to smart heuristic prep if no API key is provided or a network error occurs.
    """
    role = job_details.get("title", "Software Role")
    company = job_details.get("company", "the company")
    cand_name = candidate_profile.get("full_name", "Candidate")
    cand_role = candidate_profile.get("primary_role", "Developer")
    exp_years = candidate_profile.get("total_experience_years", 0) or 0
    skills = candidate_profile.get("technical_skills", [])[:8]
    level_hint = "student/entry-level" if exp_years <= 1.5 else "experienced professional"

    fallback = {
        "elevator_pitch": (
            f"Hi, I'm {cand_name}, a {cand_role} with hands-on experience in "
            f"{', '.join(skills[:4]) if skills else 'software development'}. "
            f"I saw {company}'s opening for {role} and I'm excited to bring my practical project experience "
            f"and fast execution to help your team ship reliable features."
        ),
        "technical_questions": [
            {
                "question": f"Walk me through a project where you used {skills[0] if skills else 'your core tech stack'} to solve a real problem.",
                "focus": "Architecture choices, trade-offs, debugging, and measurable outcomes."
            },
            {
                "question": f"How would you design and test a core feature for {role} at {company}?",
                "focus": "Clean API/component boundaries, edge cases, and error handling."
            },
            {
                "question": "What happens from the moment a user submits a request in a web app until the response renders?",
                "focus": "HTTP/REST fundamentals, state management, database queries, and latency."
            },
            {
                "question": "Describe a tough bug you fixed recently and how you isolated the root cause.",
                "focus": "Systematic debugging, logs, reproduction steps, and prevention."
            }
        ],
        "behavioral_questions": [
            {
                "question": "Tell me about a time you had to learn a new technology quickly under a deadline.",
                "focus": "Use STAR (Situation, Task, Action, Result) and highlight ownership."
            },
            {
                "question": f"Why {company}, and why this {role} position right now?",
                "focus": "Connect their product/mission directly to your skills and career goals."
            }
        ],
        "pre_apply_checklist": [
            f"Highlight {', '.join(skills[:3]) if skills else 'top relevant skills'} in the top 3rd of your resume.",
            f"Add 1–2 quantified project bullets relevant to {role}.",
            "Include a working GitHub/portfolio link and send a concise LinkedIn note after applying."
        ]
    }

    if not api_key or not api_key.strip():
        return fallback

    try:
        client = get_groq_client(api_key)
        system_prompt = """You are a Technical Hiring Manager and Career Coach.
Return ONLY valid JSON with these exact keys:
{
  "elevator_pitch": "A crisp 30-second self-introduction tailored to the candidate's level and this role",
  "technical_questions": [{"question": "...", "focus": "..."}],
  "behavioral_questions": [{"question": "...", "focus": "..."}],
  "pre_apply_checklist": ["...", "...", "..."]
}
Provide 4 technical_questions, 2 behavioral_questions, and 3 pre_apply_checklist items."""

        user_prompt = f"""Candidate Level: {level_hint} ({exp_years} years)
Role: {cand_role}
Skills: {', '.join(skills)}
Achievements: {'; '.join(candidate_profile.get('notable_achievements', [])[:2])}

Target Job: {role} at {company}
Job Description: {job_details.get('description', '')[:1500]}"""

        response, _ = call_groq_chat_completion(
            client=client,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt}
            ],
            requested_model=model,
            temperature=0.25,
            max_tokens=1100
        )
        parsed = extract_json_from_text(response.choices[0].message.content)
        for k, v in fallback.items():
            parsed.setdefault(k, v)
        return parsed
    except Exception:
        return fallback


def tailor_resume_for_job(
    api_key: str,
    candidate_profile: Dict[str, Any],
    job_details: Dict[str, Any],
    match_data: Optional[Dict[str, Any]] = None,
    model: str = DEFAULT_MODEL
) -> Dict[str, Any]:
    """
    Generate an ATS-tailored professional summary, rewritten impact bullets,
    and priority keywords for a specific job opening. Falls back gracefully without an API key.
    """
    role = job_details.get("title", "Target Role")
    company = job_details.get("company", "Target Company")
    skills = candidate_profile.get("technical_skills", [])[:10]
    ats_kw = (match_data or {}).get("ats_keywords") or skills[:6]

    fallback = {
        "tailored_summary": (
            f"{candidate_profile.get('primary_role', 'Software Engineer')} with "
            f"{candidate_profile.get('total_experience_years', 0)} years of hands-on experience in "
            f"{', '.join(skills[:5]) if skills else 'modern software engineering'}. "
            f"Focused on delivering high-impact solutions aligned with {company}'s {role} requirements."
        ),
        "tailored_bullets": [
            f"Architected and shipped production features using {', '.join(skills[:3]) if skills else 'core stack'}, improving system reliability and delivery speed.",
            f"Collaborated across engineering and product teams to integrate {', '.join(ats_kw[:3]) if ats_kw else 'scalable APIs'} with automated testing.",
            *(candidate_profile.get("notable_achievements", [])[:2])
        ][:4],
        "priority_keywords": ats_kw[:8]
    }

    if not api_key or not api_key.strip():
        return fallback

    try:
        client = get_groq_client(api_key)
        system_prompt = """You are an Executive ATS Resume Writer.
Return ONLY valid JSON with these exact keys:
{
  "tailored_summary": "2-3 sentence ATS-optimized summary tailored to the target job without fabricating experience",
  "tailored_bullets": ["4 strong action-verb + metric-oriented resume bullet points aligned to the JD"],
  "priority_keywords": ["6-8 exact ATS keywords from the JD to include"]
}"""
        user_prompt = f"""Candidate Role: {candidate_profile.get('primary_role')}
Skills: {', '.join(skills)}
Current Summary: {candidate_profile.get('summary', '')}
Achievements: {'; '.join(candidate_profile.get('notable_achievements', [])[:3])}
Recommended ATS Keywords: {', '.join(ats_kw)}

Target Job: {role} at {company}
Job Description: {job_details.get('description', '')[:1600]}"""

        response, _ = call_groq_chat_completion(
            client=client,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt}
            ],
            requested_model=model,
            temperature=0.25,
            max_tokens=900
        )
        parsed = extract_json_from_text(response.choices[0].message.content)
        for k, v in fallback.items():
            parsed.setdefault(k, v)
        return parsed
    except Exception:
        return fallback


def evaluate_mock_answer(
    api_key: str,
    question: str,
    user_answer: str,
    job_details: Dict[str, Any],
    model: str = DEFAULT_MODEL
) -> Dict[str, Any]:
    """
    Evaluate a candidate's practice interview answer and return a 0-10 score,
    strengths, improvements, and an example stronger response.
    """
    word_count = len((user_answer or "").split())
    heuristic_score = min(9, max(3, 3 + word_count // 18))
    fallback = {
        "score": heuristic_score,
        "strengths": [
            "Clear attempt to address the prompt directly.",
            "Provided relevant context" if word_count >= 25 else "Concise response"
        ],
        "improvements": [
            "Use the STAR structure (Situation, Task, Action, Result) with concrete metrics.",
            f"Tie your outcome directly to {job_details.get('title', 'the target role')} responsibilities."
        ],
        "sample_strong_answer": (
            "Start with the specific problem and scale, explain the exact technical trade-off you owned, "
            "and close with a measurable result (e.g., latency reduced by 35% or deployment time cut in half)."
        )
    }

    if not api_key or not api_key.strip() or not (user_answer or "").strip():
        return fallback

    try:
        client = get_groq_client(api_key)
        system_prompt = """You are a Senior Technical Interviewer.
Evaluate the candidate's answer and return ONLY valid JSON:
{
  "score": <integer 1-10>,
  "strengths": ["1-2 concise strengths"],
  "improvements": ["2 actionable improvements"],
  "sample_strong_answer": "A crisp, realistic 3-4 sentence model answer"
}"""
        user_prompt = f"""Target Role: {job_details.get('title')} at {job_details.get('company')}
Question: {question}
Candidate's Answer: {user_answer[:1500]}"""

        response, _ = call_groq_chat_completion(
            client=client,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt}
            ],
            requested_model=model,
            temperature=0.2,
            max_tokens=700
        )
        parsed = extract_json_from_text(response.choices[0].message.content)
        for k, v in fallback.items():
            parsed.setdefault(k, v)
        return parsed
    except Exception:
        return fallback
