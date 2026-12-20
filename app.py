"""
CareerPilot AI – Autonomous Job Matcher & Resume Intelligence Agent
Main Streamlit Application.
"""
import streamlit as st
import threading
import requests
from collections import Counter
from concurrent.futures import ThreadPoolExecutor

from config import (
    APP_TITLE, APP_SUBTITLE, APP_VERSION,
    GROQ_MODELS, DEFAULT_MODEL, SAMPLE_PROFILES,
    SCORE_HIGH_THRESHOLD, SCORE_MODERATE_THRESHOLD,
    init_session_state
)
from services.resume_parser import parse_resume_file, extract_resume_local_fallback
from services.resume_builder import build_tailored_resume_pdf
from services.groq_agent import (
    validate_groq_key,
    extract_resume_intelligence,
    match_resume_to_job,
    generate_custom_pitch,
    generate_heuristic_match,
    generate_interview_prep,
    tailor_resume_for_job,
    evaluate_mock_answer
)
from services.job_fetcher import discover_jobs, infer_candidate_level
from utils.ui_components import (
    inject_custom_css,
    render_hero_banner,
    render_persona_badge,
    render_match_score_badge,
    render_skill_pills,
    create_radar_chart,
    create_missing_skills_chart
)


def track_event(event_name: str, meta: str = "") -> None:
    """Fire-and-forget anonymous usage event to Google Form or Webhook configured in st.secrets.
    Never logs PII (no name, email, or resume content) and never blocks the UI."""
    try:
        webhook_url = st.secrets.get("ANALYTICS_WEBHOOK_URL", "")
        form_url = st.secrets.get("ANALYTICS_FORM_URL", "")
        entry_id = st.secrets.get("ANALYTICS_ENTRY_ID", "")
    except Exception:
        return

    if not webhook_url and not (form_url and entry_id):
        return

    payload_label = f"{event_name}:{meta}" if meta else event_name

    def _send():
        try:
            if webhook_url:
                requests.post(webhook_url, json={"event": event_name, "meta": meta}, timeout=3)
            elif form_url and entry_id:
                requests.post(form_url, data={entry_id: payload_label}, timeout=3)
        except Exception:
            pass

    threading.Thread(target=_send, daemon=True).start()


def is_key_limit_or_auth_error(err_msg: str) -> bool:
    """Detect whether an LLM error indicates an exhausted, rate-limited, or expired API key."""
    low = (err_msg or "").lower()
    return any(k in low for k in ["429", "rate", "limit", "quota", "exhaust", "401", "auth", "invalid api", "expired"])


def handle_shared_key_exhaustion(err_msg: str) -> bool:
    """Clear the shared secret key if it hit rate/auth limits. Returns True if cleared."""
    if st.session_state.get("using_shared_secret_key") and is_key_limit_or_auth_error(err_msg):
        st.session_state["shared_key_exhausted"] = True
        st.session_state["using_shared_secret_key"] = False
        st.session_state.groq_api_key = ""
        st.session_state.groq_key_valid = False
        return True
    return False


@st.cache_data(ttl=600, show_spinner=False)
def cached_discover_jobs(
    search_query: str,
    location: str,
    remote_only: bool,
    experience_level: str,
    date_posted_filter: str,
    rapidapi_key: str,
    limit: int,
    candidate_skills: tuple,
    target_titles: tuple,
    candidate_level: str,
) -> list:
    """Cache live job board responses for 10 minutes to speed up repeat searches."""
    return discover_jobs(
        search_query=search_query,
        location=location,
        remote_only=remote_only,
        experience_level=experience_level,
        date_posted_filter=date_posted_filter,
        rapidapi_key=rapidapi_key,
        limit=limit,
        candidate_skills=list(candidate_skills),
        target_titles=list(target_titles),
        candidate_level=candidate_level or None,
    )


def sync_live_jobs_for_profile(profile: dict) -> int:
    """Fetch and rank live internet jobs tailored to the candidate's resume profile,
    and immediately score them so every card shows instant resume-fit feedback."""
    role_query = (
        (profile.get("target_titles") or [None])[0]
        or profile.get("primary_role")
        or st.session_state.get("search_query")
        or "Software Engineer"
    )
    st.session_state.search_query = role_query
    cand_level = infer_candidate_level(
        profile.get("total_experience_years", 0) or 0,
        profile.get("primary_role", "")
    )
    discovered = cached_discover_jobs(
        search_query=role_query,
        location=st.session_state.get("search_location", "Worldwide / Anywhere"),
        remote_only=st.session_state.get("search_remote_only", True),
        experience_level=st.session_state.get("search_experience_level", "Any"),
        date_posted_filter=st.session_state.get("search_date_posted", "Last 7 Days"),
        rapidapi_key=st.session_state.get("rapidapi_key", ""),
        limit=35,
        candidate_skills=tuple(profile.get("technical_skills", [])),
        target_titles=tuple(profile.get("target_titles", [])),
        candidate_level=cand_level or "",
    )
    st.session_state.jobs_list = discovered
    st.session_state.matched_jobs = {
        job["id"]: generate_heuristic_match(profile, job)
        for job in discovered
    }
    return len(discovered)


def main():
    st.set_page_config(
        page_title="CareerPilot AI | Autonomous Job Matcher & Resume Intelligence",
        page_icon="🚀",
        layout="wide",
        initial_sidebar_state="expanded"
    )

    # Initialize session state variables
    init_session_state()

    if not st.session_state.get("visit_tracked"):
        st.session_state["visit_tracked"] = True
        track_event("page_visit")

    # Optional Streamlit Cloud Secrets fallback so new users work with zero setup
    if not st.session_state.groq_api_key and not st.session_state.get("shared_key_exhausted"):
        try:
            secret_key = st.secrets.get("GROQ_API_KEY", "")
            if secret_key:
                st.session_state.groq_api_key = secret_key
                st.session_state.groq_key_valid = True
                st.session_state["using_shared_secret_key"] = True
        except Exception:
            pass

    if not st.session_state.rapidapi_key:
        try:
            secret_rapid = st.secrets.get("RAPIDAPI_KEY", "")
            if secret_rapid:
                st.session_state.rapidapi_key = secret_rapid
        except Exception:
            pass

    # Inject high-end commercial SaaS styles
    inject_custom_css()

    # Render Hero Banner
    render_hero_banner()

    if st.session_state.get("shared_key_exhausted"):
        st.warning(
            "⚠️ **Shared AI key limit reached or expired.** Live job search & local resume matching still work 100% free — "
            "or paste your own free Groq API key from [console.groq.com/keys](https://console.groq.com/keys) in the sidebar for deep AI features."
        )

    # ---------------------------------------------------------
    # SIDEBAR: BYOK Security, Model Config, Resume Ingestion
    # ---------------------------------------------------------
    with st.sidebar:
        st.markdown("### 🔑 BYOK Cloud Intelligence")
        
        # Never expose shared secret key in the password box
        display_key_val = "" if st.session_state.get("using_shared_secret_key") else st.session_state.groq_api_key
        key_placeholder = (
            "Shared AI active (or paste your own gsk_...)"
            if st.session_state.get("using_shared_secret_key")
            else "gsk_..."
        )
        groq_key_input = st.text_input(
            "Groq API Key",
            value=display_key_val,
            type="password",
            placeholder=key_placeholder,
            help="Securely stored only in your browser session. Never written to disk."
        )
        
        if groq_key_input and groq_key_input != st.session_state.groq_api_key:
            st.session_state.groq_api_key = groq_key_input
            st.session_state.groq_key_valid = False
            st.session_state["using_shared_secret_key"] = False
            st.session_state["shared_key_exhausted"] = False

        st.markdown(
            """<div style="font-size: 0.78rem; margin-top: -8px; margin-bottom: 8px;">
            <a href="https://console.groq.com/keys" target="_blank" style="color: #818CF8; text-decoration: none;">
            &rarr; Get free Groq API key at console.groq.com
            </a>
            </div>""",
            unsafe_allow_html=True
        )

        col_val1, col_val2 = st.columns([1, 1])
        with col_val1:
            if st.button("⚡ Test Key", use_container_width=True):
                if not st.session_state.groq_api_key:
                    st.error("Please enter a Groq API key first.")
                else:
                    with st.spinner("Connecting to Groq Cloud..."):
                        valid, msg, models = validate_groq_key(st.session_state.groq_api_key)
                        st.session_state.groq_key_valid = valid
                        st.session_state.groq_validation_msg = msg
                        if valid:
                            st.success(msg)
                            if models:
                                st.session_state.available_models = models
                                if st.session_state.selected_model not in models:
                                    st.session_state.selected_model = models[0]
                                st.rerun()
                        else:
                            st.error(msg)
        
        with col_val2:
            if st.session_state.groq_key_valid:
                st.markdown("<div style='color: #10B981; font-weight: 600; padding-top: 6px; font-size: 0.82rem;'>🟢 Active</div>", unsafe_allow_html=True)
            elif st.session_state.groq_api_key:
                st.markdown("<div style='color: #F59E0B; font-weight: 500; padding-top: 6px; font-size: 0.82rem;'>🟡 Unverified</div>", unsafe_allow_html=True)

        # Dynamic Model Selector
        available_opts = st.session_state.get("available_models", list(GROQ_MODELS.keys()))
        curr_selected = st.session_state.get("selected_model", DEFAULT_MODEL)
        default_idx = available_opts.index(curr_selected) if curr_selected in available_opts else 0

        selected_model = st.selectbox(
            "Groq Reasoning Engine",
            options=available_opts,
            index=default_idx,
            format_func=lambda x: GROQ_MODELS.get(x, {}).get("name", x)
        )
        st.session_state.selected_model = selected_model
        if selected_model in GROQ_MODELS:
            st.caption(GROQ_MODELS[selected_model]["description"])
        else:
            st.caption(f"Account model ID: `{selected_model}`")

        with st.expander("⚙️ Optional RapidAPI (JSearch)", expanded=False):
            st.caption("Optional. The app includes free Remotive & open feeds out-of-the-box.")
            st.session_state.rapidapi_key = st.text_input(
                "RapidAPI Key",
                value=st.session_state.rapidapi_key,
                type="password",
                placeholder="RapidAPI Secret Key"
            )

        st.divider()

        # ---------------------------------------------------------
        # RESUME INGESTION AREA
        # ---------------------------------------------------------
        st.markdown("### 📄 Resume Ingestion")
        uploaded_file = st.file_uploader(
            "Upload Resume (PDF or DOCX)",
            type=["pdf", "docx", "txt"],
            help="Parses contact details, skills, experience, and achievements."
        )

        col_sample_title, col_sample_btn = st.columns([2, 1])
        with col_sample_title:
            sample_choice = st.selectbox(
                "Or Test with Curated Persona",
                options=["-- Select Sample --"] + list(SAMPLE_PROFILES.keys()),
                index=0
            )

        if sample_choice != "-- Select Sample --":
            if st.button("Load Persona Profile", use_container_width=True):
                chosen = SAMPLE_PROFILES[sample_choice]
                st.session_state.candidate_profile = chosen.copy()
                st.session_state.resume_raw_text = chosen.get("raw_text", "")
                st.session_state.resume_filename = f"Sample: {sample_choice}"
                with st.spinner("Syncing live jobs tailored to this profile..."):
                    job_count = sync_live_jobs_for_profile(st.session_state.candidate_profile)
                track_event("sample_loaded", sample_choice)
                st.toast(f"Loaded {sample_choice} & synced {job_count} live jobs!", icon="✅")
                st.rerun()

        if uploaded_file is not None:
            if uploaded_file.name != st.session_state.resume_filename:
                with st.spinner("Reading resume & syncing live jobs..."):
                    parse_res = parse_resume_file(uploaded_file)
                    if parse_res["success"]:
                        st.session_state.resume_raw_text = parse_res["raw_text"]
                        st.session_state.resume_filename = parse_res["filename"]

                        # Auto-extract with Groq LLM if key is active, else instant zero-key local extractor
                        extracted_profile = None
                        if st.session_state.groq_api_key:
                            ext_res = extract_resume_intelligence(
                                st.session_state.groq_api_key,
                                st.session_state.resume_raw_text,
                                model=st.session_state.selected_model
                            )
                            if ext_res["success"]:
                                extracted_profile = ext_res["data"]
                                if ext_res.get("model_used"):
                                    st.session_state.selected_model = ext_res["model_used"]
                            else:
                                if not handle_shared_key_exhaustion(ext_res.get("error", "")):
                                    st.toast("Groq AI unavailable — used instant local resume parser.", icon="⚡")

                        if extracted_profile is None:
                            extracted_profile = extract_resume_local_fallback(st.session_state.resume_raw_text)

                        st.session_state.candidate_profile = extracted_profile
                        job_count = sync_live_jobs_for_profile(extracted_profile)
                        mode_tag = "local_instant" if extracted_profile.get("extraction_mode") == "local_instant" else "groq_llm"
                        track_event("resume_uploaded", mode_tag)
                        st.toast(f"Resume ready & {job_count} live jobs matched!", icon="🚀")
                        st.rerun()
                    else:
                        st.error(parse_res.get("error", "Error reading file."))

        # Optional upgrade to Deep LLM Extraction if user later adds a Groq key
        if (
            st.session_state.candidate_profile
            and st.session_state.candidate_profile.get("extraction_mode") == "local_instant"
            and st.session_state.groq_api_key
        ):
            if st.button("🧠 Upgrade Profile with Groq AI", use_container_width=True):
                with st.spinner(f"Upgrading persona using {st.session_state.selected_model}..."):
                    ext_res = extract_resume_intelligence(
                        st.session_state.groq_api_key,
                        st.session_state.resume_raw_text,
                        model=st.session_state.selected_model
                    )
                    if ext_res["success"]:
                        st.session_state.candidate_profile = ext_res["data"]
                        job_count = sync_live_jobs_for_profile(st.session_state.candidate_profile)
                        st.toast(f"Profile upgraded & {job_count} live jobs re-matched!", icon="🚀")
                        st.rerun()

        # Live Persona Badge in Sidebar
        if st.session_state.candidate_profile:
            render_persona_badge(st.session_state.candidate_profile)
            if st.button("🔄 Reset Candidate Profile", use_container_width=True):
                st.session_state.candidate_profile = None
                st.session_state.resume_raw_text = ""
                st.session_state.resume_filename = ""
                st.session_state.jobs_list = []
                st.session_state.matched_jobs = {}
                st.rerun()

    # ---------------------------------------------------------
    # MAIN PANEL TABS
    # ---------------------------------------------------------
    tab_profile, tab_jobs, tab_analytics, tab_outreach, tab_interview = st.tabs([
        "👤 Candidate Profile & Skill Matrix",
        "🎯 Live Job Feed & Match Radar",
        "📊 ATS Analytics & Gap Radar",
        "✉️ 1-Click Outreach Generator",
        "🎤 Interview & Hiring Prep"
    ])

    # =========================================================
    # TAB 1: CANDIDATE PROFILE & SKILL MATRIX
    # =========================================================
    with tab_profile:
        if not st.session_state.candidate_profile:
            st.info("👋 **Welcome to CareerPilot AI!** To begin, upload your resume in the sidebar or load one of the instant sample personas.")
            
            # Showcase quick card
            col_sc1, col_sc2 = st.columns(2)
            with col_sc1:
                st.markdown("""
                <div class="glass-card">
                    <h3 style="color: #60A5FA; margin-top: 0;">🚀 Instant Demo Mode</h3>
                    <p style="color: #94A3B8; font-size: 0.9rem;">
                    Don't have a resume file handy? Select <strong>'Senior Full-Stack AI Engineer'</strong> in the sidebar to test full live job discovery, deep match scoring, and personalized pitch generation immediately.
                    </p>
                </div>
                """, unsafe_allow_html=True)
            with col_sc2:
                st.markdown("""
                <div class="glass-card">
                    <h3 style="color: #34D399; margin-top: 0;">🔒 Security & Privacy First</h3>
                    <p style="color: #94A3B8; font-size: 0.9rem;">
                    Your Groq API key and resume details stay securely in your ephemeral browser session state. No database storage, no tracking, and 100% BYOK compliance.
                    </p>
                </div>
                """, unsafe_allow_html=True)
        else:
            profile = st.session_state.candidate_profile

            col_p1, col_p2 = st.columns([1.2, 1])

            with col_p1:
                st.markdown("#### 📋 Core Persona Details")
                
                c_name_col, c_exp_col = st.columns([2, 1])
                with c_name_col:
                    new_name = st.text_input("Full Name", value=profile.get("full_name", ""))
                with c_exp_col:
                    new_exp = st.number_input("Years Experience", value=float(profile.get("total_experience_years", 3.0)), step=0.5)

                c_role_col, c_email_col = st.columns([1.2, 1])
                with c_role_col:
                    new_role = st.text_input("Primary Role", value=profile.get("primary_role", "Software Engineer"))
                with c_email_col:
                    new_email = st.text_input("Email", value=profile.get("email", ""))

                c_link_col, c_port_col = st.columns(2)
                with c_link_col:
                    new_linkedin = st.text_input("LinkedIn Profile", value=profile.get("linkedin_url", ""))
                with c_port_col:
                    new_portfolio = st.text_input("Portfolio / GitHub", value=profile.get("portfolio_url", ""))

                new_summary = st.text_area("Executive Summary", value=profile.get("summary", ""), height=100)

                # Target Job Titles
                st.markdown("##### 🎯 Target Titles")
                current_targets = profile.get("target_titles", [])
                target_str = st.text_input("Target Titles (comma-separated)", value=", ".join(current_targets))

            with col_p2:
                st.markdown("#### 🛠️ Technical Skill Matrix")
                current_skills = profile.get("technical_skills", [])
                
                # Render visual skill pills
                st.markdown(render_skill_pills(current_skills, "matched"), unsafe_allow_html=True)
                
                st.markdown("<div style='height: 12px;'></div>", unsafe_allow_html=True)
                skills_str = st.text_area(
                    "Edit Technical Skills (comma-separated)",
                    value=", ".join(current_skills),
                    height=130,
                    help="Add or remove skills to calibrate matchmaking"
                )

                st.markdown("##### 💡 Domain Expertise & Soft Skills")
                domain_str = st.text_input("Domain Expertise", value=", ".join(profile.get("domain_expertise", [])))
                soft_str = st.text_input("Soft Skills", value=", ".join(profile.get("soft_skills", [])))

                if st.button("💾 Save Profile Changes", type="primary", use_container_width=True):
                    profile["full_name"] = new_name
                    profile["total_experience_years"] = new_exp
                    profile["primary_role"] = new_role
                    profile["email"] = new_email
                    profile["linkedin_url"] = new_linkedin
                    profile["portfolio_url"] = new_portfolio
                    profile["summary"] = new_summary
                    profile["target_titles"] = [t.strip() for t in target_str.split(",") if t.strip()]
                    profile["technical_skills"] = [s.strip() for s in skills_str.split(",") if s.strip()]
                    profile["domain_expertise"] = [d.strip() for d in domain_str.split(",") if d.strip()]
                    profile["soft_skills"] = [s.strip() for s in soft_str.split(",") if s.strip()]
                    st.session_state.candidate_profile = profile
                    st.toast("Profile successfully updated!", icon="✨")
                    st.rerun()

            # Achievements Section
            with st.expander("🏆 Notable Achievements & Education", expanded=False):
                achievements = profile.get("notable_achievements", [])
                for i, ach in enumerate(achievements):
                    st.markdown(f"- {ach}")
                education = profile.get("education", [])
                if education:
                    st.markdown("**Education:**")
                    for edu in education:
                        st.markdown(f"- {edu}")

    # =========================================================
    # TAB 2: LIVE JOB FEED & MATCH RADAR
    # =========================================================
    with tab_jobs:
        st.markdown("### 🔍 Live Job Discovery & Radar")
        
        # Search Filters Header
        # Simple, Clean Search Filters Row
        with st.container():
            fcol1, fcol2, fcol3, fcol4 = st.columns([1.8, 1.5, 1.1, 1.0])
            
            default_query = "Full Stack Engineer"
            if st.session_state.candidate_profile and st.session_state.candidate_profile.get("primary_role"):
                default_query = st.session_state.candidate_profile["primary_role"]

            with fcol1:
                search_query = st.text_input("🎯 Role / Skills", value=st.session_state.search_query or default_query)
                st.session_state.search_query = search_query
            with fcol2:
                loc_options = [
                    "🇮🇳 India (All Cities & Remote)",
                    "🌍 Worldwide / Anywhere",
                    "📍 Gurugram / Delhi NCR",
                    "📍 Bengaluru",
                    "📍 Mumbai"
                ]
                curr_loc = st.session_state.search_location
                loc_idx = 0 if "india" in curr_loc.lower() else 1
                for i_loc, opt_loc in enumerate(loc_options):
                    if curr_loc.lower() in opt_loc.lower() or opt_loc.lower() in curr_loc.lower():
                        loc_idx = i_loc
                        break
                search_loc = st.selectbox("🌍 Location (India / Worldwide)", loc_options, index=loc_idx)
                st.session_state.search_location = search_loc
            with fcol3:
                date_options = ["🔥 Last 24 Hours", "Last 3 Days", "Last 7 Days", "Anytime"]
                current_date = st.session_state.get("search_date_posted", "Last 7 Days")
                date_idx = 2
                for idx, opt in enumerate(date_options):
                    if current_date in opt or opt in current_date:
                        date_idx = idx
                        break
                search_date = st.selectbox("⏱️ Date Posted", date_options, index=date_idx)
                st.session_state.search_date_posted = search_date
            with fcol4:
                search_exp = st.selectbox("Experience", ["Any", "Intern / Student", "Entry", "Mid-Level", "Senior", "Lead / Staff"], index=0)
                st.session_state.search_experience_level = search_exp

        # Single Primary Search Button after filters
        if st.button("🔍 Search Live Jobs", type="primary", use_container_width=True):
            with st.spinner("Searching live jobs & matching to your resume..."):
                profile = st.session_state.candidate_profile or {}
                cand_level = (
                    infer_candidate_level(profile.get("total_experience_years", 0) or 0, profile.get("primary_role", ""))
                    if profile else None
                )
                is_worldwide = "worldwide" in search_loc.lower()
                discovered = cached_discover_jobs(
                    search_query=search_query,
                    location=search_loc,
                    remote_only=is_worldwide,
                    experience_level=search_exp,
                    date_posted_filter=search_date,
                    rapidapi_key=st.session_state.rapidapi_key,
                    limit=35,
                    candidate_skills=tuple(profile.get("technical_skills", [])),
                    target_titles=tuple(profile.get("target_titles", [])),
                    candidate_level=cand_level or "",
                )
                st.session_state.jobs_list = discovered
                if profile:
                    st.session_state.matched_jobs = {
                        job["id"]: generate_heuristic_match(profile, job)
                        for job in discovered
                    }
                    # Parallel Deep Groq AI scoring for top 5 matches when API key is active
                    if st.session_state.groq_api_key and discovered:
                        top_jobs = discovered[:min(5, len(discovered))]
                        api_k = st.session_state.groq_api_key
                        sel_model = st.session_state.selected_model

                        def _score_one(job_item):
                            return job_item["id"], match_resume_to_job(
                                api_key=api_k,
                                candidate_profile=profile,
                                job_details=job_item,
                                model=sel_model
                            )

                        with ThreadPoolExecutor(max_workers=5) as pool:
                            for j_id, match_res in pool.map(_score_one, top_jobs):
                                if not match_res.get("success") and handle_shared_key_exhaustion(match_res.get("error", "")):
                                    continue
                                st.session_state.matched_jobs[j_id] = match_res.get("data", st.session_state.matched_jobs[j_id])
                track_event("job_searched", "worldwide" if is_worldwide else "india")
                st.toast(f"Found {len(discovered)} live jobs for {search_loc}!", icon="🎯")
                st.rerun()
        # Score, Sort & Status Filter Bar
        sf_col1, sf_col2, sf_col3 = st.columns([1.4, 1.3, 1.3])
        with sf_col1:
            if st.session_state.matched_jobs:
                score_filter = st.selectbox(
                    "🎯 Filter by AI Match",
                    ["All Postings", f"High Matches (>={SCORE_HIGH_THRESHOLD}%)", f"Moderate Matches (>={SCORE_MODERATE_THRESHOLD}%)"],
                    index=0
                )
            else:
                score_filter = "All Postings"
        with sf_col2:
            sort_by = st.selectbox("↕️ Sort Jobs By", ["AI Match Score", "Newest First", "Query Relevance"], index=0)
        with sf_col3:
            status_filter = st.selectbox("📌 Tracker Status", ["All Statuses", "⭐ Saved", "✅ Applied", "🎤 Interviewing"], index=0)

        st.markdown("<div style='height: 10px;'></div>", unsafe_allow_html=True)

        # Check if jobs exist
        if not st.session_state.jobs_list:
            st.info("💡 Click **'🔍 Search Live Jobs'** above to search live opportunities matching your profile.")
        else:
            display_jobs = list(st.session_state.jobs_list)

            # Apply score filter
            if score_filter.startswith("High Matches"):
                display_jobs = [j for j in display_jobs if st.session_state.matched_jobs.get(j["id"], {}).get("match_score", 0) >= SCORE_HIGH_THRESHOLD]
            elif score_filter.startswith("Moderate Matches"):
                display_jobs = [j for j in display_jobs if st.session_state.matched_jobs.get(j["id"], {}).get("match_score", 0) >= SCORE_MODERATE_THRESHOLD]

            # Apply tracker status filter
            if status_filter != "All Statuses":
                display_jobs = [j for j in display_jobs if st.session_state.job_statuses.get(j["id"]) == status_filter]

            # Apply sort
            if sort_by == "Newest First":
                display_jobs.sort(key=lambda j: j.get("hours_ago", 999.0))
            elif sort_by == "Query Relevance":
                display_jobs.sort(key=lambda j: j.get("relevance_score", 0), reverse=True)
            elif st.session_state.matched_jobs:
                display_jobs.sort(
                    key=lambda j: st.session_state.matched_jobs.get(j["id"], {}).get("match_score", 0),
                    reverse=True
                )

            saved_cnt = sum(1 for v in st.session_state.job_statuses.values() if v == "⭐ Saved")
            applied_cnt = sum(1 for v in st.session_state.job_statuses.values() if v == "✅ Applied")
            interview_cnt = sum(1 for v in st.session_state.job_statuses.values() if v == "🎤 Interviewing")
            st.markdown(
                f"**Showing {len(display_jobs)} live opportunities** &nbsp;|&nbsp; "
                f"⭐ Saved: **{saved_cnt}** &nbsp;&bull;&nbsp; ✅ Applied: **{applied_cnt}** &nbsp;&bull;&nbsp; 🎤 Interviewing: **{interview_cnt}**"
            )

            # Render Job Cards
            for job in display_jobs:
                job_id = job["id"]
                match_data = st.session_state.matched_jobs.get(job_id)

                with st.container(border=True):
                    # Top Row: Title, Company, Match Score Badge
                    card_c1, card_c2 = st.columns([3, 1.2])
                    with card_c1:
                        st.markdown(f'<div class="job-title">{job["title"]}</div>', unsafe_allow_html=True)
                        st.markdown(
                            f'<div class="job-company">🏢 {job["company"]} &nbsp;&bull;&nbsp; 🌍 {job["location"]} &nbsp;&bull;&nbsp; 💼 {job["job_type"]}</div>',
                            unsafe_allow_html=True
                        )
                    with card_c2:
                        if match_data:
                            score = match_data.get("match_score", 0)
                            st.markdown(render_match_score_badge(score), unsafe_allow_html=True)
                        else:
                            st.markdown('<span class="badge-pill badge-primary">Unanalyzed</span>', unsafe_allow_html=True)

                    # Tags, Recency & Salary
                    tag_html = ""
                    # 24h Recency Badge
                    p_date = job.get("posted_date", "Recently")
                    h_ago = job.get("hours_ago", 24.0)
                    if h_ago <= 24.0:
                        tag_html += f'<span class="badge-pill badge-warning" style="margin-right: 6px;">🔥 {p_date} (Last 24h)</span>'
                    else:
                        tag_html += f'<span class="badge-pill badge-primary" style="margin-right: 6px;">⏱️ {p_date}</span>'

                    # Search Relevancy
                    if job.get("relevance_score"):
                        tag_html += f'<span class="badge-pill badge-cyan" style="margin-right: 6px;">🎯 {job["relevance_score"]}% Query Match</span>'

                    if job.get("salary") and "Disclosed" not in job["salary"]:
                        tag_html += f'<span class="badge-pill badge-success" style="margin-right: 6px;">💰 {job["salary"]}</span>'
                    if job.get("is_remote"):
                        tag_html += '<span class="badge-pill badge-cyan" style="margin-right: 6px;">🌐 Worldwide Remote</span>'
                    tag_html += f'<span class="badge-pill badge-primary" style="margin-right: 6px;">📈 {job.get("experience_level", "Mid-Level")}</span>'
                    tag_html += f'<span style="font-size: 0.75rem; color: #64748B;">Source: {job.get("source", "Web Feed")}</span>'
                    
                    st.markdown(f"<div style='margin-top: 8px; margin-bottom: 12px;'>{tag_html}</div>", unsafe_allow_html=True)

                    # Snippet
                    st.markdown(f"<p style='color: #CBD5E1; font-size: 0.88rem; line-height: 1.5;'>{job['description_snippet']}</p>", unsafe_allow_html=True)

                    # Match details if available
                    if match_data:
                        mcol1, mcol2 = st.columns(2)
                        with mcol1:
                            st.markdown("<strong style='color: #34D399; font-size: 0.85rem;'>✅ Why You're a Fit:</strong>", unsafe_allow_html=True)
                            reasons = match_data.get("fit_reasons", [])
                            for r in reasons:
                                st.markdown(f"<div style='color: #94A3B8; font-size: 0.82rem; margin-bottom: 2px;'>&bull; {r}</div>", unsafe_allow_html=True)
                                
                            matched_skills = match_data.get("matched_skills", [])
                            if matched_skills:
                                st.markdown("<div style='margin-top: 6px; font-size: 0.78rem; color: #6EE7B7;'><strong>Matched Skills:</strong></div>", unsafe_allow_html=True)
                                st.markdown(render_skill_pills(matched_skills, "matched"), unsafe_allow_html=True)

                        with mcol2:
                            st.markdown("<strong style='color: #F87171; font-size: 0.85rem;'>⚠️ Missing Qualifications & Skill Gaps:</strong>", unsafe_allow_html=True)
                            gaps = match_data.get("skill_gaps", [])
                            if gaps:
                                for g in gaps:
                                    st.markdown(f"<div style='color: #94A3B8; font-size: 0.82rem; margin-bottom: 2px;'>&bull; {g}</div>", unsafe_allow_html=True)
                            else:
                                st.markdown("<div style='color: #64748B; font-size: 0.82rem;'>No major gaps detected.</div>", unsafe_allow_html=True)

                            ats_kw = match_data.get("ats_keywords", [])
                            if ats_kw:
                                st.markdown("<div style='margin-top: 6px; font-size: 0.78rem; color: #C4B5FD;'><strong>Recommended ATS Keywords:</strong></div>", unsafe_allow_html=True)
                                st.markdown(render_skill_pills(ats_kw, "ats"), unsafe_allow_html=True)

                    # Action buttons in bottom row
                    bcol1, bcol2, bcol3, bcol4, bcol5 = st.columns([1.2, 1.2, 1.1, 1.0, 1.0])
                    with bcol1:
                        if job.get("apply_url"):
                            st.link_button("🔗 View & Apply", job["apply_url"], use_container_width=True)
                    with bcol2:
                        with st.popover("✉️ Tailored Pitch", use_container_width=True):
                            if match_data and match_data.get("tailored_outreach_pitch"):
                                pitch = match_data["tailored_outreach_pitch"]
                                st.markdown("##### 🚀 1-Click Hiring Manager Pitch")
                                st.text_area("Copy Message:", value=pitch, height=140, key=f"pitch_pop_{job_id}")
                                st.caption("Tailored specifically for this opening using your resume highlights.")
                            else:
                                st.info("Upload a resume or load a persona to generate a customized outreach pitch.")
                    with bcol3:
                        with st.popover("✨ Tailor Resume", use_container_width=True):
                            if not st.session_state.candidate_profile:
                                st.info("Upload a resume or load a sample profile first.")
                            else:
                                if st.button("⚡ Build Tailored Resume PDF", key=f"tailor_btn_{job_id}", use_container_width=True):
                                    with st.spinner("Tailoring resume & generating ATS PDF..."):
                                        t_res = tailor_resume_for_job(
                                            api_key=st.session_state.groq_api_key,
                                            candidate_profile=st.session_state.candidate_profile,
                                            job_details=job,
                                            match_data=match_data,
                                            model=st.session_state.selected_model
                                        )
                                        t_res["pdf_bytes"] = build_tailored_resume_pdf(
                                            candidate_profile=st.session_state.candidate_profile,
                                            job_details=job,
                                            tailored_data=t_res
                                        )
                                        st.session_state.tailored_resumes[job_id] = t_res
                                tailored = st.session_state.tailored_resumes.get(job_id)
                                if tailored:
                                    if tailored.get("pdf_bytes"):
                                        safe_company = "".join(c if c.isalnum() else "_" for c in job["company"].lower()).strip("_") or "role"
                                        safe_name = "".join(c if c.isalnum() else "_" for c in (st.session_state.candidate_profile.get("full_name") or "resume").lower()).strip("_")
                                        st.download_button(
                                            "📥 Download Tailored Resume (PDF)",
                                            data=tailored["pdf_bytes"],
                                            file_name=f"{safe_name}_tailored_{safe_company}.pdf",
                                            mime="application/pdf",
                                            type="primary",
                                            use_container_width=True,
                                            key=f"dl_tailor_pdf_{job_id}"
                                        )
                                    st.markdown("**Tailored Summary**")
                                    st.info(tailored.get("tailored_summary", ""))
                                    st.markdown("**ATS-Aligned Impact Bullets**")
                                    bullets_md = "\n".join(f"- {b}" for b in tailored.get("tailored_bullets", []))
                                    st.markdown(bullets_md)
                    with bcol4:
                        with st.popover("📄 Full Spec", use_container_width=True):
                            st.markdown(f"### {job['title']} at {job['company']}")
                            st.markdown(job.get("description", "No extended description provided."))
                    with bcol5:
                        status_opts = ["New", "⭐ Saved", "✅ Applied", "🎤 Interviewing"]
                        curr_status = st.session_state.job_statuses.get(job_id, "New")
                        new_status = st.selectbox(
                            "Status",
                            status_opts,
                            index=status_opts.index(curr_status) if curr_status in status_opts else 0,
                            key=f"status_{job_id}",
                            label_visibility="collapsed"
                        )
                        if new_status != curr_status:
                            if new_status == "New":
                                st.session_state.job_statuses.pop(job_id, None)
                            else:
                                st.session_state.job_statuses[job_id] = new_status
                            st.rerun()

    # =========================================================
    # TAB 3: ATS ANALYTICS & GAP RADAR
    # =========================================================
    with tab_analytics:
        st.markdown("### 📊 Market Alignment & ATS Optimization Intelligence")
        
        if not st.session_state.matched_jobs:
            st.info("💡 Upload a resume or search jobs in **Tab 2** to unlock interactive market radar and ATS keyword optimization analytics.")
        else:
            scores = [m.get("match_score", 0) for m in st.session_state.matched_jobs.values()]
            avg_score = round(sum(scores) / len(scores), 1) if scores else 0
            high_count = sum(1 for s in scores if s >= SCORE_HIGH_THRESHOLD)
            mod_count = sum(1 for s in scores if SCORE_MODERATE_THRESHOLD <= s < SCORE_HIGH_THRESHOLD)

            # Metrics Row
            mcol1, mcol2, mcol3, mcol4 = st.columns(4)
            with mcol1:
                st.markdown(f"""
                <div class="metric-card">
                    <div class="metric-value" style="color: #818CF8;">{len(st.session_state.matched_jobs)}</div>
                    <div class="metric-label">Analyzed Roles</div>
                </div>
                """, unsafe_allow_html=True)
            with mcol2:
                st.markdown(f"""
                <div class="metric-card">
                    <div class="metric-value" style="color: #38BDF8;">{avg_score}%</div>
                    <div class="metric-label">Average Match Score</div>
                </div>
                """, unsafe_allow_html=True)
            with mcol3:
                st.markdown(f"""
                <div class="metric-card">
                    <div class="metric-value" style="color: #34D399;">{high_count}</div>
                    <div class="metric-label">High Matches (&ge;75%)</div>
                </div>
                """, unsafe_allow_html=True)
            with mcol4:
                st.markdown(f"""
                <div class="metric-card">
                    <div class="metric-value" style="color: #FBBF24;">{mod_count}</div>
                    <div class="metric-label">Moderate Alignment</div>
                </div>
                """, unsafe_allow_html=True)

            st.markdown("<div style='height: 18px;'></div>", unsafe_allow_html=True)

            # Visualizations Row: Radar Chart + Skill Gap Frequency
            rcol1, rcol2 = st.columns([1.1, 1])

            # Gather job tags and candidate skills
            cand_skills = st.session_state.candidate_profile.get("technical_skills", []) if st.session_state.candidate_profile else []
            all_tags = []
            for j in st.session_state.jobs_list:
                all_tags.extend(j.get("tags", []))
            tag_counts = dict(Counter(all_tags))

            with rcol1:
                st.markdown("#### 📡 ATS Market Alignment Radar")
                radar_fig = create_radar_chart(cand_skills, tag_counts)
                st.plotly_chart(radar_fig, use_container_width=True)

            with rcol2:
                st.markdown("#### 🚨 Missing Skill Frequency")
                # Gather all skill gaps across matched jobs
                all_gaps = []
                for m in st.session_state.matched_jobs.values():
                    all_gaps.extend(m.get("skill_gaps", []))
                gap_counts = dict(Counter(all_gaps))
                
                gap_fig = create_missing_skills_chart(gap_counts)
                if gap_fig:
                    st.plotly_chart(gap_fig, use_container_width=True)
                else:
                    st.markdown("<div style='color: #64748B;'>No significant gaps accumulated.</div>", unsafe_allow_html=True)

            # Actionable ATS Keyword Checklist
            st.divider()
            st.markdown("#### 🎯 Critical ATS Keywords to Weave Into Your Resume")
            all_ats_keywords = []
            for m in st.session_state.matched_jobs.values():
                all_ats_keywords.extend(m.get("ats_keywords", []))
            
            top_ats = [k for k, _ in Counter(all_ats_keywords).most_common(12)]
            if top_ats:
                st.markdown(render_skill_pills(top_ats, "ats"), unsafe_allow_html=True)
                st.caption("These keywords appeared most frequently across scanned job descriptions. Adding them to your experience bullet points can dramatically boost ATS parsing pass-rates.")

    # =========================================================
    # TAB 4: OUTREACH GENERATOR
    # =========================================================
    with tab_outreach:
        st.markdown("### ✉️ 1-Click Executive Outreach Hub")
        st.caption("Generate hyper-personalized, human-sounding connection messages and cold emails tailored to hiring managers.")

        if not st.session_state.jobs_list:
            st.info("💡 Discover jobs in Tab 2 to select a target company and hiring manager.")
        else:
            job_titles = [f"{j['title']} @ {j['company']}" for j in st.session_state.jobs_list]
            selected_job_idx = st.selectbox(
                "Select Target Job Opportunity",
                options=range(len(job_titles)),
                format_func=lambda i: job_titles[i]
            )
            target_job = st.session_state.jobs_list[selected_job_idx]

            ocol1, ocol2 = st.columns(2)
            with ocol1:
                channel = st.selectbox(
                    "Outreach Channel",
                    ["LinkedIn Direct Message", "Cold Email to Hiring Manager", "Short Cover Letter Snippet"],
                    index=0
                )
            with ocol2:
                tone = st.selectbox(
                    "Tone of Voice",
                    [
                        "Professional & Value-Driven",
                        "Direct, Concise & Impactful",
                        "Consultative & Technical",
                        "Warm & Conversational"
                    ],
                    index=0
                )

            if st.button("🚀 Generate Tailored Pitch", type="primary"):
                if not st.session_state.groq_api_key:
                    st.error("Please enter your Groq API key in the sidebar.")
                elif not st.session_state.candidate_profile:
                    st.error("Please upload or load a candidate profile first.")
                else:
                    with st.spinner("Crafting tailored message with Groq..."):
                        pitch_text = generate_custom_pitch(
                            api_key=st.session_state.groq_api_key,
                            candidate_profile=st.session_state.candidate_profile,
                            job_details=target_job,
                            tone=tone,
                            channel=channel,
                            model=st.session_state.selected_model
                        )
                        if pitch_text.startswith("Could not generate pitch:") and handle_shared_key_exhaustion(pitch_text):
                            st.warning("⚠️ Shared AI key limit reached or expired! Please paste your own free Groq API key from console.groq.com/keys in the sidebar.")
                        else:
                            st.session_state.active_pitches[target_job["id"]] = pitch_text
                            track_event("pitch_generated", channel)
                            st.toast("Pitch Generated!", icon="✍️")

            current_pitch = st.session_state.active_pitches.get(target_job["id"], "")
            if current_pitch:
                st.markdown("<div style='height: 12px;'></div>", unsafe_allow_html=True)
                st.markdown("#### 📝 Generated Outreach Message")
                pitch_box = st.text_area(
                    "Copy or Edit Message:",
                    value=current_pitch,
                    height=200,
                    key=f"outreach_box_{target_job['id']}"
                )
                
                p_dl_col1, p_dl_col2 = st.columns([1, 3])
                with p_dl_col1:
                    st.download_button(
                        label="📥 Download Pitch (.txt)",
                        data=pitch_box,
                        file_name=f"pitch_{target_job['company'].lower().replace(' ', '_')}.txt",
                        mime="text/plain",
                        use_container_width=True
                    )

    # =========================================================
    # TAB 5: INTERVIEW & HIRING PREP
    # =========================================================
    with tab_interview:
        st.markdown("### 🎤 Interview & Hiring Readiness Studio")
        st.caption("From student/fresher internships to senior roles — get your 30-second pitch, likely interview questions, and pre-apply checklist.")

        if not st.session_state.candidate_profile or not st.session_state.jobs_list:
            st.info("💡 Upload your resume (or load a sample profile) in the sidebar to auto-sync live jobs and unlock tailored interview prep.")
        else:
            prep_titles = [f"{j['title']} @ {j['company']}" for j in st.session_state.jobs_list]
            prep_idx = st.selectbox(
                "Select Job to Prepare For",
                options=range(len(prep_titles)),
                format_func=lambda i: prep_titles[i],
                key="interview_job_select"
            )
            prep_job = st.session_state.jobs_list[prep_idx]
            prep_job_id = prep_job["id"]

            if st.button("🎯 Generate Interview & Hiring Kit", type="primary"):
                with st.spinner(f"Building interview prep for {prep_job['title']} at {prep_job['company']}..."):
                    prep_data = generate_interview_prep(
                        api_key=st.session_state.groq_api_key,
                        candidate_profile=st.session_state.candidate_profile,
                        job_details=prep_job,
                        model=st.session_state.selected_model
                    )
                    st.session_state.interview_prep[prep_job_id] = prep_data
                    track_event("interview_prep_generated")
                    st.toast("Interview & Hiring Kit Ready!", icon="🎤")

            prep_result = st.session_state.interview_prep.get(prep_job_id)
            if prep_result:
                st.markdown("#### 🗣️ Your 30-Second Elevator Pitch")
                st.info(prep_result.get("elevator_pitch", ""))

                icol1, icol2 = st.columns(2)
                with icol1:
                    st.markdown("#### 💻 Likely Technical Questions")
                    for idx_q, q in enumerate(prep_result.get("technical_questions", []), 1):
                        with st.expander(f"Q{idx_q}: {q.get('question', '')}", expanded=(idx_q == 1)):
                            st.markdown(f"**What Interviewers Look For:** {q.get('focus', '')}")

                with icol2:
                    st.markdown("#### 🤝 Behavioral & Culture Questions")
                    for idx_b, b in enumerate(prep_result.get("behavioral_questions", []), 1):
                        with st.expander(f"B{idx_b}: {b.get('question', '')}", expanded=True):
                            st.markdown(f"**How to Answer:** {b.get('focus', '')}")

                    st.markdown("#### ✅ Pre-Apply Resume Checklist")
                    for item in prep_result.get("pre_apply_checklist", []):
                        st.markdown(f"- {item}")

                st.divider()
                st.markdown("#### 🎯 Interactive Mock Interview Practice")
                all_questions = [
                    q.get("question", "")
                    for q in (prep_result.get("technical_questions", []) + prep_result.get("behavioral_questions", []))
                    if q.get("question")
                ]
                if all_questions:
                    chosen_q = st.selectbox(
                        "Pick a question to practice:",
                        options=all_questions,
                        key=f"mock_q_{prep_job_id}"
                    )
                    user_ans = st.text_area(
                        "Write your answer (tip: use Situation → Task → Action → Result):",
                        height=130,
                        placeholder="Type your response here...",
                        key=f"mock_ans_{prep_job_id}"
                    )
                    if st.button("📝 Evaluate My Answer", key=f"mock_eval_{prep_job_id}"):
                        if not user_ans.strip():
                            st.warning("Please write a short answer first.")
                        else:
                            with st.spinner("Evaluating your response..."):
                                fb = evaluate_mock_answer(
                                    api_key=st.session_state.groq_api_key,
                                    question=chosen_q,
                                    user_answer=user_ans,
                                    job_details=prep_job,
                                    model=st.session_state.selected_model
                                )
                                st.session_state.mock_feedback[f"{prep_job_id}::{chosen_q}"] = fb

                    fb_data = st.session_state.mock_feedback.get(f"{prep_job_id}::{chosen_q}")
                    if fb_data:
                        st.success(f"**Mock Score: {fb_data.get('score', 0)} / 10**")
                        fcol1, fcol2 = st.columns(2)
                        with fcol1:
                            st.markdown("**✅ Strengths**")
                            for s in fb_data.get("strengths", []):
                                st.markdown(f"- {s}")
                        with fcol2:
                            st.markdown("**🔧 How to Improve**")
                            for imp in fb_data.get("improvements", []):
                                st.markdown(f"- {imp}")
                        st.info(f"**💡 Example Strong Answer:** {fb_data.get('sample_strong_answer', '')}")


if __name__ == "__main__":
    main()
