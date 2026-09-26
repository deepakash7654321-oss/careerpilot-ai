"""
Reusable UI Components, CSS Glassmorphic Styling, and Plotly Visualizations.
Designed for commercial SaaS aesthetics.
"""
import plotly.graph_objects as go
import plotly.express as px
import streamlit as st
from typing import Dict, Any, List
from config import COLOR_PALETTE


def inject_custom_css():
    """Inject custom modern CSS for high-end SaaS styling."""
    css = f"""
    <style>
    @import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@300;400;500;600;700;800&family=JetBrains+Mono:wght@400;500&display=swap');

    html, body, [class*="css"] {{
        font-family: 'Plus Jakarta Sans', -apple-system, BlinkMacSystemFont, sans-serif;
    }}

    /* Top App Header Banner */
    .hero-container {{
        background: linear-gradient(135deg, rgba(30, 41, 59, 0.9) 0%, rgba(15, 23, 42, 0.95) 100%);
        border: 1px solid rgba(255, 255, 255, 0.08);
        border-radius: 16px;
        padding: 24px 28px;
        margin-bottom: 24px;
        box-shadow: 0 10px 30px -10px rgba(0, 0, 0, 0.5);
        backdrop-filter: blur(16px);
        position: relative;
        overflow: hidden;
    }}

    .hero-container::before {{
        content: "";
        position: absolute;
        top: -60px;
        right: -60px;
        width: 200px;
        height: 200px;
        background: radial-gradient(circle, rgba(99, 102, 241, 0.25) 0%, rgba(6, 182, 212, 0.05) 70%, transparent 100%);
        border-radius: 50%;
        filter: blur(30px);
        pointer-events: none;
    }}

    .hero-title {{
        font-size: 2.1rem;
        font-weight: 800;
        background: linear-gradient(90deg, #FFFFFF 0%, #C7D2FE 50%, #38BDF8 100%);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        margin: 0;
        letter-spacing: -0.03em;
    }}

    .hero-subtitle {{
        font-size: 0.98rem;
        color: #94A3B8;
        margin-top: 6px;
        margin-bottom: 12px;
        font-weight: 400;
    }}

    .badge-pill {{
        display: inline-flex;
        align-items: center;
        gap: 6px;
        padding: 4px 12px;
        border-radius: 9999px;
        font-size: 0.76rem;
        font-weight: 600;
        letter-spacing: 0.02em;
        text-transform: uppercase;
    }}

    .badge-primary {{
        background: rgba(99, 102, 241, 0.15);
        border: 1px solid rgba(99, 102, 241, 0.4);
        color: #A5B4FC;
    }}

    .badge-success {{
        background: rgba(16, 185, 129, 0.15);
        border: 1px solid rgba(16, 185, 129, 0.4);
        color: #6EE7B7;
    }}

    .badge-warning {{
        background: rgba(245, 158, 11, 0.15);
        border: 1px solid rgba(245, 158, 11, 0.4);
        color: #FCD34D;
    }}

    .badge-danger {{
        background: rgba(239, 68, 68, 0.15);
        border: 1px solid rgba(239, 68, 68, 0.4);
        color: #FCA5A5;
    }}

    .badge-cyan {{
        background: rgba(6, 182, 212, 0.15);
        border: 1px solid rgba(6, 182, 212, 0.4);
        color: #67E8F9;
    }}

    /* Card styling */
    .glass-card {{
        background: rgba(30, 41, 59, 0.75);
        border: 1px solid rgba(255, 255, 255, 0.07);
        border-radius: 14px;
        padding: 20px;
        margin-bottom: 16px;
        box-shadow: 0 4px 20px -2px rgba(0, 0, 0, 0.35);
        transition: transform 0.2s ease, border-color 0.2s ease;
    }}

    .glass-card:hover {{
        border-color: rgba(99, 102, 241, 0.4);
        transform: translateY(-2px);
    }}

    /* Job Card Header */
    .job-title {{
        font-size: 1.25rem;
        font-weight: 700;
        color: #F8FAFC;
        margin-bottom: 4px;
    }}

    .job-company {{
        font-size: 0.95rem;
        font-weight: 600;
        color: #60A5FA;
    }}

    /* Skill Pill */
    .skill-tag {{
        display: inline-block;
        padding: 3px 10px;
        margin: 2px 4px 4px 0;
        border-radius: 6px;
        font-size: 0.78rem;
        font-weight: 500;
        background: rgba(255, 255, 255, 0.06);
        border: 1px solid rgba(255, 255, 255, 0.12);
        color: #E2E8F0;
    }}

    .skill-tag-matched {{
        background: rgba(16, 185, 129, 0.12);
        border: 1px solid rgba(16, 185, 129, 0.35);
        color: #6EE7B7;
    }}

    .skill-tag-gap {{
        background: rgba(239, 68, 68, 0.12);
        border: 1px solid rgba(239, 68, 68, 0.35);
        color: #FCA5A5;
    }}

    .skill-tag-ats {{
        background: rgba(139, 92, 246, 0.12);
        border: 1px solid rgba(139, 92, 246, 0.35);
        color: #C4B5FD;
    }}

    /* Persona mini badge */
    .persona-badge {{
        background: linear-gradient(135deg, rgba(99, 102, 241, 0.15) 0%, rgba(6, 182, 212, 0.1) 100%);
        border: 1px solid rgba(99, 102, 241, 0.3);
        border-radius: 10px;
        padding: 12px 14px;
        margin-top: 12px;
        margin-bottom: 12px;
    }}

    /* Metric Card */
    .metric-card {{
        background: rgba(15, 23, 42, 0.7);
        border: 1px solid rgba(255, 255, 255, 0.08);
        border-radius: 12px;
        padding: 16px;
        text-align: center;
    }}
    .metric-value {{
        font-size: 1.8rem;
        font-weight: 800;
        color: #F8FAFC;
    }}
    .metric-label {{
        font-size: 0.78rem;
        color: #94A3B8;
        text-transform: uppercase;
        letter-spacing: 0.05em;
        margin-top: 4px;
    }}

    /* Streamlit tabs customization */
    .stTabs [data-baseweb="tab-list"] {{
        gap: 8px;
        border-bottom: 1px solid rgba(255, 255, 255, 0.1);
        padding-bottom: 4px;
    }}
    .stTabs [data-baseweb="tab"] {{
        border-radius: 8px 8px 0 0;
        padding: 10px 18px;
        font-weight: 600;
        font-size: 0.9rem;
    }}
    </style>
    """
    st.markdown(css, unsafe_allow_html=True)


def render_hero_banner():
    """Render the top visual banner."""
    html_code = """
    <div class="hero-container">
        <div style="display: flex; justify-content: space-between; align-items: flex-start; flex-wrap: wrap; gap: 12px;">
            <div>
                <div style="display: flex; align-items: center; gap: 10px; margin-bottom: 8px;">
                    <span class="badge-pill badge-primary">⚡ Powered by Groq Cloud</span>
                    <span class="badge-pill badge-cyan">Llama 3.3 70B & 3.1 8B</span>
                    <span class="badge-pill badge-success">Live Job Discovery</span>
                </div>
                <h1 class="hero-title">CareerPilot AI</h1>
                <p class="hero-subtitle">Autonomous Resume Intelligence, Multi-Source Job Radar & AI Matchmaking Engine</p>
            </div>
            <div style="text-align: right; min-width: 140px;">
                <div style="font-size: 0.75rem; color: #94A3B8; text-transform: uppercase; letter-spacing: 0.05em;">Security Architecture</div>
                <div style="font-size: 0.85rem; color: #34D399; font-weight: 600; margin-top: 3px;">🔒 BYOK Zero-Storage</div>
            </div>
        </div>
    </div>
    """
    st.markdown(html_code, unsafe_allow_html=True)


def render_match_score_badge(score: int) -> str:
    """Return formatted HTML for a match score badge."""
    if score >= 75:
        badge_class = "badge-success"
        label = "High Match"
        icon = "🎯"
    elif score >= 50:
        badge_class = "badge-warning"
        label = "Moderate Match"
        icon = "⚖️"
    else:
        badge_class = "badge-danger"
        label = "Low Alignment"
        icon = "⚠️"

    return f"""
    <span class="badge-pill {badge_class}" style="font-size: 0.88rem; padding: 6px 14px;">
        {icon} <strong>{score}%</strong> &nbsp;|&nbsp; {label}
    </span>
    """


def render_skill_pills(skills: List[str], skill_type: str = "default") -> str:
    """Render list of skills as HTML pills."""
    if not skills:
        return "<span style='color: #64748B; font-size: 0.8rem;'>None detected</span>"
        
    tag_class = "skill-tag"
    if skill_type == "matched":
        tag_class = "skill-tag skill-tag-matched"
    elif skill_type == "gap":
        tag_class = "skill-tag skill-tag-gap"
    elif skill_type == "ats":
        tag_class = "skill-tag skill-tag-ats"

    pills = [f'<span class="{tag_class}">{s}</span>' for s in skills]
    return f"<div style='display: flex; flex-wrap: wrap; gap: 4px; margin-top: 4px;'>{''.join(pills)}</div>"


def render_persona_badge(profile: Dict[str, Any]):
    """Render live candidate persona badge for the sidebar."""
    if not profile:
        return
        
    name = profile.get("full_name", "Candidate")
    role = profile.get("primary_role", "Professional")
    years = profile.get("total_experience_years", 0)
    skills = profile.get("technical_skills", [])
    
    html_code = f"""
    <div class="persona-badge">
        <div style="font-size: 0.72rem; text-transform: uppercase; letter-spacing: 0.05em; color: #818CF8; font-weight: 700;">
            Active Persona Ingested
        </div>
        <div style="font-size: 1.05rem; font-weight: 700; color: #F8FAFC; margin-top: 2px;">
            {name}
        </div>
        <div style="font-size: 0.83rem; color: #38BDF8; font-weight: 500;">
            {role} &bull; {years} yrs exp
        </div>
        <div style="font-size: 0.75rem; color: #94A3B8; margin-top: 6px;">
            <strong>{len(skills)}</strong> technical skills indexed
        </div>
    </div>
    """
    st.sidebar.markdown(html_code, unsafe_allow_html=True)


def create_score_gauge(score: int, title: str = "Match Score") -> go.Figure:
    """Create a sleek Gauge chart for match scoring."""
    fig = go.Figure(go.Indicator(
        mode="gauge+number",
        value=score,
        title={'text': title, 'font': {'size': 16, 'color': '#F8FAFC'}},
        number={'suffix': "%", 'font': {'size': 32, 'color': '#F8FAFC'}},
        gauge={
            'axis': {'range': [None, 100], 'tickwidth': 1, 'tickcolor': "#475569"},
            'bar': {'color': COLOR_PALETTE["primary"]},
            'bgcolor': "#1E293B",
            'borderwidth': 1,
            'bordercolor': "#334155",
            'steps': [
                {'range': [0, 50], 'color': "rgba(239, 68, 68, 0.25)"},
                {'range': [50, 75], 'color': "rgba(245, 158, 11, 0.25)"},
                {'range': [75, 100], 'color': "rgba(16, 185, 129, 0.3)"}
            ],
            'threshold': {
                'line': {'color': "#10B981", 'width': 3},
                'thickness': 0.8,
                'value': score
            }
        }
    ))
    
    fig.update_layout(
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font={'color': "#F8FAFC", 'family': "Plus Jakarta Sans"},
        height=210,
        margin=dict(l=25, r=25, t=35, b=10)
    )
    return fig


def create_radar_chart(
    candidate_skills: List[str], 
    job_tags_counts: Dict[str, int]
) -> go.Figure:
    """Create an ATS Market Alignment Radar Chart."""
    if not job_tags_counts:
        # Default representative categories
        categories = ["Full-Stack", "Cloud & DevOps", "AI / LLMs", "Databases", "System Design", "Leadership"]
        cand_values = [85, 75, 90, 80, 78, 82]
        market_values = [80, 85, 70, 75, 85, 70]
    else:
        top_market = sorted(job_tags_counts.items(), key=lambda x: x[1], reverse=True)[:6]
        categories = [k for k, _ in top_market]
        market_values = [v * 15 for _, v in top_market]
        
        # Check candidate alignment
        cand_lower = [s.lower() for s in candidate_skills]
        cand_values = []
        for cat in categories:
            match = any(cat.lower() in s or s in cat.lower() for s in cand_lower)
            cand_values.append(90 if match else 40)

    fig = go.Figure()

    fig.add_trace(go.Scatterpolar(
        r=cand_values,
        theta=categories,
        fill='toself',
        name='Candidate Strength',
        line_color='#6366F1',
        fillcolor='rgba(99, 102, 241, 0.35)'
    ))
    
    fig.add_trace(go.Scatterpolar(
        r=market_values,
        theta=categories,
        fill='toself',
        name='Market Job Demand',
        line_color='#06B6D4',
        fillcolor='rgba(6, 182, 212, 0.25)'
    ))

    fig.update_layout(
        polar=dict(
            radialaxis=dict(
                visible=True,
                range=[0, 100],
                showticklabels=False,
                linecolor="#334155",
                gridcolor="#334155"
            ),
            angularaxis=dict(
                linecolor="#334155",
                gridcolor="#334155",
                tickfont=dict(color="#CBD5E1", size=11)
            ),
            bgcolor="rgba(30, 41, 59, 0.5)"
        ),
        paper_bgcolor="rgba(0,0,0,0)",
        font=dict(color="#F8FAFC", family="Plus Jakarta Sans"),
        legend=dict(
            orientation="h",
            yanchor="bottom",
            y=-0.2,
            xanchor="center",
            x=0.5,
            font=dict(color="#94A3B8")
        ),
        height=320,
        margin=dict(l=35, r=35, t=20, b=30)
    )
    return fig


def create_missing_skills_chart(gap_frequency: Dict[str, int]) -> go.Figure:
    """Create a horizontal bar chart showing the most common skill gaps."""
    if not gap_frequency:
        return None
        
    items = sorted(gap_frequency.items(), key=lambda x: x[1], reverse=True)[:8]
    skills = [k for k, _ in items]
    counts = [v for _, v in items]
    
    fig = go.Figure(go.Bar(
        x=counts,
        y=skills,
        orientation='h',
        marker=dict(
            color=counts,
            colorscale=[[0, '#F59E0B'], [1, '#EF4444']],
            line=dict(color='rgba(255,255,255,0.1)', width=1)
        )
    ))
    
    fig.update_layout(
        title=dict(text="Top In-Demand Skills Missing Across Opportunities", font=dict(color="#F8FAFC", size=14)),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(15, 23, 42, 0.4)",
        font=dict(color="#94A3B8", family="Plus Jakarta Sans"),
        xaxis=dict(title="Job Postings Requesting This Skill", gridcolor="#334155", showline=False),
        yaxis=dict(autorange="reversed", gridcolor="rgba(0,0,0,0)"),
        height=280,
        margin=dict(l=10, r=20, t=40, b=30)
    )
    return fig
