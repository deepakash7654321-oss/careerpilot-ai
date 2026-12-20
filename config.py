"""
CareerPilot AI - Configuration & Constants
"""
import streamlit as st

# Application Constants
APP_TITLE = "CareerPilot AI"
APP_SUBTITLE = "Autonomous Job Matcher & Resume Intelligence Agent"
APP_VERSION = "2.0.0"

# Groq Model Configurations (Current 2026 Production Catalog)
GROQ_MODELS = {
    "meta-llama/llama-4-scout-17b-16e-instruct": {
        "name": "Llama 4 Scout (17B)",
        "description": "Next-gen Meta Llama 4 reasoning engine on Groq LPU (Recommended)",
        "context_window": 131072,
        "is_default": True
    },
    "meta-llama/llama-4-maverick-17b-128e-instruct": {
        "name": "Llama 4 Maverick (17B)",
        "description": "High-throughput Meta Llama 4 instruction-tuned model",
        "context_window": 131072,
        "is_default": False
    },
    "openai/gpt-oss-120b": {
        "name": "OpenAI GPT-OSS (120B)",
        "description": "Flagship 120B parameter deep reasoning model",
        "context_window": 131072,
        "is_default": False
    },
    "qwen/qwen3-32b": {
        "name": "Qwen 3 (32B)",
        "description": "Top-tier technical skill extraction and matching engine",
        "context_window": 131072,
        "is_default": False
    },
    "qwen/qwen3.8-27b": {
        "name": "Qwen 3.8 (27B)",
        "description": "Ultra-fast technical reasoning model",
        "context_window": 131072,
        "is_default": False
    },
    "openai/gpt-oss-20b": {
        "name": "OpenAI GPT-OSS (20B)",
        "description": "Lightweight high-speed general intelligence model",
        "context_window": 65536,
        "is_default": False
    }
}

DEFAULT_MODEL = "meta-llama/llama-4-scout-17b-16e-instruct"

# Match Thresholds
SCORE_HIGH_THRESHOLD = 75
SCORE_MODERATE_THRESHOLD = 50

# Colors for UI & Visualizations
COLOR_PALETTE = {
    "primary": "#6366F1",       # Indigo
    "primary_dark": "#4F46E5",
    "primary_light": "#818CF8",
    "secondary": "#06B6D4",     # Cyan
    "accent": "#8B5CF6",        # Violet
    "success": "#10B981",       # Emerald
    "warning": "#F59E0B",       # Amber
    "danger": "#EF4444",        # Rose
    "dark_bg": "#0F172A",       # Slate 900
    "card_bg": "#1E293B",       # Slate 800
    "card_border": "#334155",   # Slate 700
    "text_main": "#F8FAFC",     # Slate 50
    "text_muted": "#94A3B8"     # Slate 400
}

# Sample Resumes for 1-Click Showcase
SAMPLE_PROFILES = {
    "Student / Fresher AI & Web Intern": {
        "full_name": "Aarav Sharma",
        "email": "aarav.sharma.dev@gmail.com",
        "phone": "+91 98765 43210",
        "linkedin_url": "https://linkedin.com/in/aarav-sharma-dev",
        "portfolio_url": "https://github.com/aarav-sharma-dev",
        "primary_role": "Software & AI Engineering Intern",
        "target_titles": [
            "Software Engineering Intern",
            "Python Developer Intern",
            "Full Stack Developer",
            "Junior AI Engineer",
            "Frontend Developer Intern"
        ],
        "total_experience_years": 0.5,
        "summary": "Final-year B.Tech Computer Science student with hands-on project experience in Python, React, FastAPI, and LLM APIs. Built 3 full-stack web apps and open-source automation tools; seeking an internship or entry-level software role.",
        "technical_skills": [
            "Python", "JavaScript", "TypeScript", "React", "HTML", "CSS",
            "FastAPI", "Node.js", "SQL", "Git", "Docker", "TailwindCSS", "REST APIs"
        ],
        "soft_skills": [
            "Fast Learner", "Problem Solving", "Team Collaboration", "Communication"
        ],
        "domain_expertise": [
            "Full-Stack Web Development", "AI/LLM Integrations", "Backend APIs"
        ],
        "education": [
            "B.Tech in Computer Science & Engineering (2022 - 2026)"
        ],
        "notable_achievements": [
            "Built an AI Resume & Job Matcher web app using Python, Streamlit, and Groq API.",
            "Solved 350+ DSA problems and contributed to 2 college hackathon-winning projects."
        ],
        "raw_text": """Aarav Sharma | Software & AI Engineering Intern
aarav.sharma.dev@gmail.com | +91 98765 43210 | Bengaluru, India

SUMMARY
Final-year B.Tech CSE student passionate about building full-stack web applications and AI-powered tools with Python, React, and FastAPI.

SKILLS
Python, JavaScript, TypeScript, React, FastAPI, Node.js, SQL, Git, Docker, TailwindCSS, REST APIs

PROJECTS
- CareerPilot AI: Built an autonomous job matcher using Python, Streamlit, and Groq LLM APIs.
- CampusConnect: Full-stack student portal in React and Node.js serving 500+ students.

EDUCATION
B.Tech in Computer Science & Engineering (Expected 2026)"""
    },
    "Senior Full-Stack AI Engineer": {
        "full_name": "Alex Vance",
        "email": "alex.vance.dev@gmail.com",
        "phone": "+1 (555) 349-8201",
        "linkedin_url": "https://linkedin.com/in/alex-vance-ai",
        "portfolio_url": "https://alexvance.io",
        "primary_role": "Senior Full-Stack AI Engineer",
        "target_titles": [
            "Senior Full-Stack Engineer",
            "AI Application Engineer",
            "Staff Software Engineer",
            "LLM Platform Engineer"
        ],
        "total_experience_years": 6.5,
        "summary": "Full-Stack Software Engineer with 6+ years specializing in building scalable web applications, distributed microservices, and LLM-powered agentic systems. Expert in TypeScript, Python, React, Next.js, FastAPI, and cloud-native AI architectures on AWS and GCP.",
        "technical_skills": [
            "Python", "TypeScript", "JavaScript", "React", "Next.js", "FastAPI",
            "Node.js", "PostgreSQL", "Redis", "Docker", "Kubernetes", "AWS",
            "LangChain", "LlamaIndex", "Groq API", "OpenAI API", "Vector Databases",
            "Pinecone", "TailwindCSS", "GraphQL", "CI/CD", "Git"
        ],
        "soft_skills": [
            "Technical Leadership", "System Architecture", "Cross-Functional Collaboration",
            "Agile/Scrum", "Mentorship", "Problem Solving"
        ],
        "domain_expertise": [
            "Generative AI & LLM Agents", "Cloud-Native SaaS", "High-Throughput APIs", "Developer Tooling"
        ],
        "education": [
            "B.S. in Computer Science - University of California, Berkeley (2018)"
        ],
        "notable_achievements": [
            "Architected an enterprise LLM retrieval pipeline serving 1.2M queries/month with sub-200ms latency.",
            "Led a team of 5 engineers to re-platform core fintech SaaS to Next.js and FastAPI, cutting cloud costs by 38%.",
            "Published open-source AI agent tooling with 1,500+ GitHub stars."
        ],
        "raw_text": """Alex Vance | Senior Full-Stack AI Engineer
alex.vance.dev@gmail.com | +1 (555) 349-8201 | San Francisco, CA | https://linkedin.com/in/alex-vance-ai

PROFESSIONAL SUMMARY
Senior Full-Stack Engineer with 6.5 years of experience delivering high-scale cloud platforms and autonomous AI agent systems. Proficient across Python, TypeScript, React, Next.js, and modern AI engineering stack.

TECHNICAL SKILLS
Languages: Python, TypeScript, JavaScript, SQL, HTML/CSS
Frontend: React, Next.js, TailwindCSS, Redux Toolkit, WebSockets
Backend: FastAPI, Node.js, Express, PostgreSQL, Redis, GraphQL
Cloud & DevOps: AWS (ECS, Lambda, S3, RDS), Docker, Kubernetes, GitHub Actions, Terraform
AI / LLM: Groq API, LangChain, LlamaIndex, OpenAI, Pinecone, Vector Embeddings, RAG Architectures

EXPERIENCE
Senior AI & Full-Stack Engineer | Nexus Technologies (2022 - Present)
- Engineered a generative AI co-pilot platform using FastAPI, Groq LLM pipelines, and React, increasing enterprise customer productivity by 42%.
- Built vector search infrastructure indexing 10M+ documents in Pinecone with hybrid BM25 search.
- Mentored 4 junior and mid-level software engineers in modern async Python and state management.

Full-Stack Software Engineer | CloudScale Inc. (2019 - 2022)
- Built customer-facing dashboard in Next.js/React handling 800k monthly active users.
- Migrated legacy monolithic services to containerized Docker microservices on AWS ECS.

EDUCATION
B.S. in Computer Science, UC Berkeley (2018)"""
    },
    "Product Manager - AI & Cloud": {
        "full_name": "Sophia Martinez",
        "email": "sophia.martinez.pm@gmail.com",
        "phone": "+1 (555) 782-9014",
        "linkedin_url": "https://linkedin.com/in/sophia-martinez-pm",
        "portfolio_url": "https://sophiamartinez.design",
        "primary_role": "Lead Product Manager",
        "target_titles": [
            "Lead Product Manager",
            "Director of Product",
            "Senior AI Product Manager",
            "Technical Product Manager"
        ],
        "total_experience_years": 8.0,
        "summary": "Product leader with 8 years driving 0-to-1 enterprise B2B SaaS and AI product lines from discovery to multi-million dollar ARR. Adept at customer discovery, data-driven roadmapping, and managing cross-functional engineering teams.",
        "technical_skills": [
            "Product Strategy", "User Research", "Roadmapping", "A/B Testing",
            "SQL", "Amplitude", "Mixpanel", "Jira", "Figma", "PRDs",
            "AI/ML Concepts", "REST APIs", "Growth Analytics"
        ],
        "soft_skills": [
            "Executive Communication", "Stakeholder Management", "Negotiation",
            "Team Building", "Customer Empathy"
        ],
        "domain_expertise": [
            "B2B SaaS", "Enterprise Software", "AI Platform Products", "Product-Led Growth"
        ],
        "education": [
            "MBA - Northwestern Kellogg School of Management",
            "B.A. in Economics - University of Michigan"
        ],
        "notable_achievements": [
            "Launched AI analytics suite resulting in $4.2M in ARR within the first 12 months.",
            "Spearheaded user onboarding redesign that boosted activation rate from 24% to 51%."
        ],
        "raw_text": """Sophia Martinez | Lead Product Manager
sophia.martinez.pm@gmail.com | New York, NY | https://linkedin.com/in/sophia-martinez-pm

SUMMARY
8 years of product management experience leading high-growth SaaS platforms and AI features. Proven track record of scaling user retention, revenue growth, and cross-functional teams.

SKILLS: Product Strategy, User Research, Roadmapping, SQL, Amplitude, Jira, Figma, Agile, LLM Productization.

EXPERIENCE:
Principal Product Manager | Synthetix AI (2021 - Present)
- Formulated product roadmap for AI insights assistant used by Fortune 500 customers.
Senior Product Manager | Databoard Inc. (2018 - 2021)
- Managed growth engineering team; increased product activation by 35%."""
    }
}


def init_session_state():
    """Ensure all required session state keys exist."""
    defaults = {
        "groq_api_key": "",
        "rapidapi_key": "",
        "groq_key_valid": False,
        "groq_validation_msg": "",
        "selected_model": DEFAULT_MODEL,
        "available_models": list(GROQ_MODELS.keys()),
        "resume_raw_text": "",
        "resume_filename": "",
        "candidate_profile": None,
        "jobs_list": [],
        "matched_jobs": {},  # job_id -> match analysis dict
        "job_statuses": {},  # job_id -> Saved / Applied / Interviewing
        "interview_prep": {},  # job_id -> prep dict
        "active_pitches": {},  # job_id -> generated outreach text
        "tailored_resumes": {},  # job_id -> tailored resume bullets/summary
        "mock_feedback": {},  # prep_key -> mock interview evaluation
        "search_query": "Full Stack Engineer",
        "search_location": "Worldwide / Anywhere",
        "search_date_posted": "Last 7 Days",
        "search_remote_only": True,
        "search_experience_level": "Any"
    }
    for key, val in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = val
