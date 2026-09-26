# 🚀 CareerPilot AI – Autonomous Job Matcher & Resume Intelligence Agent

[![Streamlit](https://img.shields.io/badge/Streamlit-1.64+-FF4B4B.svg)](https://streamlit.io)
[![Groq Cloud](https://img.shields.io/badge/AI%20Engine-Groq%20Cloud%20LPU-F05A28.svg)](https://groq.com)
[![Python](https://img.shields.io/badge/Python-3.10+-3776AB.svg)](https://python.org)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![Security: BYOK Zero-Storage](https://img.shields.io/badge/Security-BYOK%20Zero--Storage-10B981.svg)]()

> **CareerPilot AI** is a production-grade, autonomous talent intelligence platform built with Python, Streamlit, and Groq Cloud LPUs. It ingests resumes in multiple formats, discovers live tech opportunities across worldwide developer feeds posted in the last 24 hours, executes deterministic gap analysis, and crafts personalized executive outreach pitches in seconds.

---

## 📑 Table of Contents
1. [🌟 Product Overview & Core Capabilities](#-product-overview--core-capabilities)
2. [🏗️ System Architecture & End-to-End Pipeline](#️-system-architecture--end-to-end-pipeline)
3. [🖥️ Complete Dashboard Walkthrough (Tab by Tab)](#️-complete-dashboard-walkthrough-tab-by-tab)
4. [🌐 How the Worldwide 24-Hour Online Aggregator Works](#-how-the-worldwide-24-hour-online-aggregator-works)
5. [🔒 BYOK Security & Dynamic Model Cascade](#-byok-security--dynamic-model-cascade)
6. [📂 Project Directory Structure](#-project-directory-structure)
7. [⚡ Quick Start & Local Setup](#-quick-start--local-setup)
8. [🚀 Deployment to Streamlit Community Cloud](#-deployment-to-streamlit-community-cloud)
9. [🛠️ Troubleshooting & FAQ](#️-troubleshooting--faq)
10. [📄 License & Credits](#-license--credits)

---

## 🌟 Product Overview & Core Capabilities

| Capability | What It Does | Why It Matters |
| :--- | :--- | :--- |
| **BYOK Zero-Disk Security** | API keys and candidate data are kept strictly in browser `st.session_state`. | Enterprise-grade privacy; no database storage, zero credential leaks. |
| **Resume Intelligence Pipeline** | Ingests PDF, DOCX, and TXT; extracts contact info, normalized skills, domain expertise, and quantified achievements into clean JSON. | Standardizes diverse resume layouts into an actionable profile. |
| **Instant Demo Personas** | Pre-loaded profiles (*Senior Full-Stack AI Engineer*, *Lead Product Manager*). | Full 1-click feature exploration without needing a local resume file. |
| **Global 24h Job Discovery** | Pulls active postings from Jobicy, Remotive, and Arbeitnow with strict timestamp parsing. | Focuses your search strictly on active, fresh listings across worldwide markets. |
| **Deterministic AI Matchmaker** | Calculates an objective Match Score (0–100%), highlights concrete fit reasons, flags missing skill gaps, and recommends ATS keywords. | Eliminates guesswork and guides resume tailoring before applying. |
| **ATS Radar & Analytics** | Plotly polar radar chart comparing candidate skills vs. market demand, plus a missing-skills frequency chart. | Delivers clear visual market intelligence. |
| **1-Click Executive Outreach Hub** | Crafts custom messages for LinkedIn DMs, Cold Emails, and Cover Letters in 4 distinct voice tones. | Boosts response rates with personalized, non-robotic outreach. |

---

## 🏗️ System Architecture & End-to-End Pipeline

```mermaid
flowchart TD
    subgraph INGESTION["1. Resume Ingestion & Intelligence"]
        A["📄 Upload Resume (PDF / DOCX / TXT) or Choose Persona"] --> B["🧹 services/resume_parser.py<br/>(Text normalization & Unicode cleaning)"]
        B --> C["🧠 Groq Cloud Agent<br/>(JSON Schema extraction: skills, roles, exp)"]
        C --> D["👤 Tab 1: Candidate Persona & Skill Matrix"]
    end

    subgraph DISCOVERY["2. Global 24h Job Discovery"]
        E["🔍 Search Query + Global Location + ⏱️ Last 24 Hours"] --> F["🌐 services/job_fetcher.py<br/>(Jobicy + Remotive + Arbeitnow + JSearch)"]
        F --> G["⏱️ Recency Calculation (hours_ago <= 36h UTC)"]
        G --> H["🎯 Relevancy Ranking (Title + Tags + Description)"]
        H --> I["🎯 Tab 2: Ranked Job Cards with Recency Badges"]
    end

    subgraph MATCHMAKING["3. Deterministic AI Matchmaking"]
        D & I --> J["⚡ services/groq_agent.py<br/>(Profile + Spec Gap Analysis via LPU)"]
        J --> K["🎯 Match Score (0-100%) + Fit Reasons"]
        J --> L["⚠️ Missing Qualifications & Skill Gaps"]
        J --> M["🟣 Recommended ATS Keywords"]
        J --> N["✉️ 1-Click Hiring Manager Pitch"]
    end

    subgraph ANALYTICS["4. Visual Analytics & Outreach Hub"]
        K & L --> O["📊 Tab 3: Plotly Market Alignment Radar & Gap Chart"]
        N --> P["✉️ Tab 4: Multi-Channel Outreach Hub (LinkedIn / Email)"]
    end
```

---

## 🖥️ Complete Dashboard Walkthrough (Tab by Tab)

CareerPilot AI is organized into **4 specialized dashboard tabs**:

```text
┌────────────────────────────────────────────────────────────────────────────────────────┐
│                                    CareerPilot AI                                      │
├─────────────────────┬───────────────────┬──────────────────────┬───────────────────────┤
│ 👤 Candidate Profile│ 🎯 Live Job Feed  │ 📊 ATS Analytics     │ ✉️ 1-Click Outreach   │
│   & Skill Matrix    │   & Match Radar   │   & Gap Radar        │   Generator           │
└─────────────────────┴───────────────────┴──────────────────────┴───────────────────────┘
```

### 👤 TAB 1: Candidate Profile & Skill Matrix
* **Persona & Contact Information:** Displays extracted full name, primary title, total years of experience, email, LinkedIn, and portfolio links.
* **Interactive Skill Matrix:** All extracted technical skills (Languages, Frameworks, Cloud, Databases) render as clickable pill badges.
* **Live In-Place Editing:** Tweak skills, target job titles, or executive summary text directly in the dashboard and click **"💾 Save Profile Changes"** to recalibrate matchmaking.
* **Education & Notable Achievements:** Review extracted degrees and metric-driven career milestones.

### 🎯 TAB 2: Live Job Feed & Match Radar
* **Worldwide Job Aggregator Bar:**
  - **Role / Skills:** Filter by keyword (e.g. `Full Stack Engineer`, `Python`, `AI Engineer`).
  - **Global Location:** Defaults to `Worldwide / Anywhere` for international remote opportunities.
  - **Date Posted:** Select `🔥 Last 24 Hours`, `Last 3 Days`, `Last 7 Days`, or `Anytime`.
  - **Remote Only:** Toggle to restrict search strictly to remote roles.
* **Action Buttons:**
  - **🚀 Fetch Online Jobs (Worldwide 24h):** Concurrently aggregates live jobs from Jobicy, Remotive, and global boards.
  - **⚡ Run AI Matchmaking:** Triggers Groq Cloud LPU to score all listings in batch with an active progress bar.
* **Rich Job Cards Display:**
  - **Score Badge:** Emerald (`>=75%` High), Amber (`50-74%` Moderate), Red (`<50%` Low).
  - **Recency Tag:** `🔥 3h ago (Last 24h)` showing exact elapsed time.
  - **Relevancy Tag:** `🎯 85% Query Match` showing query alignment.
  - **✅ Why You're a Fit:** Top 3-4 bullet points highlighting matched strengths.
  - **⚠️ Skill Gaps & Weaknesses:** Explicit list of requested technologies missing from your profile.
  - **🟣 Recommended ATS Keywords:** Critical phrases to add to your resume for this role.
  - **✉️ View Tailored Pitch:** Direct preview of a personalized hiring manager message.
  - **🔗 View & Apply to Role:** One-click link to the official application page.

### 📊 TAB 3: ATS Analytics & Gap Radar
* **Executive Summary Metrics:** Total Analyzed Roles, Average Match Score, High Match Count, and Moderate Match Count.
* **📡 ATS Market Alignment Radar (Plotly):** A polar radar visualization overlaying candidate strength against live market job demand across core competencies (Full-Stack, Cloud & DevOps, AI/LLMs, Databases, System Design).
* **🚨 Missing Skill Frequency Chart:** Horizontal bar chart highlighting the most frequent missing qualifications across all scanned roles.
* **🎯 Critical ATS Keywords Checklist:** Aggregated list of the top 12 most frequent keywords found across job specs to incorporate into your resume.

### ✉️ TAB 4: 1-Click Executive Outreach Hub
* **Target Job Selector:** Choose any discovered position from the dropdown menu.
* **Multi-Channel Format:**
  - **LinkedIn Direct Message:** Concise, high-impact note (80–120 words).
  - **Cold Email to Hiring Manager:** Includes an eye-catching subject line and value proposition (150–200 words).
  - **Short Cover Letter Snippet:** Formal, polished introductory snippet (180–240 words).
* **Tone of Voice Customization:** Choose between *Professional & Value-Driven*, *Direct & Impactful*, *Consultative & Technical*, or *Warm & Conversational*.
* **Export Options:** Edit text in-browser, copy to clipboard, or click **"📥 Download Pitch (.txt)"**.

---

## 🌐 How the Worldwide 24-Hour Online Aggregator Works

When you click **"Fetch Online Jobs (Worldwide 24h)"**, CareerPilot executes a resilient multi-stage aggregation pipeline:

1. **Multi-Feed Concurrent Fetching:**
   - **Jobicy Global API:** Fetches up to 50 active developer jobs published worldwide.
   - **Remotive Developer API:** Fetches international remote engineering roles.
   - **Arbeitnow Public API:** Fetches European and global tech postings.
   - **Curated High-Demand Feed:** Supplements top-tier roles (Stripe, Vercel, Datadog, Linear) with sub-hour timestamps.

2. **Normalized UTC Timestamping:**
   Every posting's date (`pubDate`, `publication_date`, or Unix timestamp) is converted into UTC:
   $$\text{hours\_ago} = \frac{\text{datetime.now(UTC)} - \text{published\_datetime}}{3600}$$
   If `Last 24 Hours` is selected, only postings with $\text{hours\_ago} \le 36.0$ are retained (allowing for all international UTC timezone offsets from UTC-12 to UTC+14).

3. **Smart Semantic Relevancy Scoring (0–100%):**
   Search keywords are tokenized and scored against listing attributes:
   - **Exact title match:** $+60$ points
   - **Token matches in title:** $+25$ points each
   - **Token matches in tags:** $+15$ points each
   - **Token matches in description:** $+8$ points each

4. **Dual-Tier Ranking:**
   Results are sorted first by **Relevance Score** (descending), and secondarily by **Recency** (freshest jobs first).

---

## 🔒 BYOK Security & Dynamic Model Cascade

CareerPilot AI operates strictly under a **Bring-Your-Own-Key (BYOK)** security model:

* **Zero Disk Persistence:** Your Groq API key is stored exclusively inside Streamlit's ephemeral `st.session_state`. It is never written to disk, logged to terminal, or stored in any database.
* **Universal Key Validation:** Validates connectivity by querying `client.models.list()`, measuring network latency, and discovering accessible models without hardcoded dependencies.
* **Autonomous Model Cascade:** If a requested model is deprecated or unavailable, [`groq_agent.py`](file:///c:/Users/dell/Desktop/ai-agent/services/groq_agent.py) automatically falls back through active models on your account:
  1. `meta-llama/llama-4-scout-17b-16e-instruct`
  2. `meta-llama/llama-4-maverick-17b-128e-instruct`
  3. `openai/gpt-oss-120b`
  4. `qwen/qwen3-32b`
  5. `openai/gpt-oss-20b`
* **Multi-Stage JSON Extraction:** Includes regex fallback parsing to gracefully handle responses from models that do not natively support `response_format={"type": "json_object"}`.

---

## 📂 Project Directory Structure

```text
careerpilot-ai/
├── .streamlit/
│   └── config.toml          # Dark theme palette (#0F172A) & server settings
├── services/
│   ├── __init__.py
│   ├── resume_parser.py     # PDF & DOCX text extraction, normalization, and table parsing
│   ├── groq_agent.py        # Groq LPU client, dynamic model discovery, gap analysis & pitches
│   └── job_fetcher.py       # Multi-source 24h global aggregator (Jobicy, Remotive, Arbeitnow)
├── utils/
│   ├── __init__.py
│   └── ui_components.py     # Glassmorphic CSS, score badges, Plotly radar & missing skill charts
├── sample_resumes/
│   └── alex_vance_resume.txt# Sample resume for upload testing
├── app.py                   # Master Streamlit dashboard application
├── config.py                # Model configurations, color palette, session management, personas
├── requirements.txt         # Production pinned dependencies
├── test_pipeline.py         # Automated integrity test suite
├── .gitignore               # Excludes .venv/, __pycache__/, and secrets
└── README.md                # Comprehensive documentation & portfolio guide
```

---

## ⚡ Quick Start & Local Setup

### Prerequisites
* Python 3.10, 3.11, 3.12, or 3.14+
* A free Groq Cloud API Key from [console.groq.com/keys](https://console.groq.com/keys)

### Step 1: Clone the Repository
```bash
git clone https://github.com/YOUR-USERNAME/careerpilot-ai.git
cd careerpilot-ai
```

### Step 2: Set Up Virtual Environment

**On Windows (PowerShell):**
```powershell
python -m venv .venv
.\.venv\Scripts\activate
```

**On macOS / Linux:**
```bash
python3 -m venv .venv
source .venv/bin/activate
```

### Step 3: Install Dependencies
```bash
pip install -r requirements.txt
```

### Step 4: Run Integrity Verification Suite
```bash
python test_pipeline.py
```
*Expected output: `ALL TESTS PASSED WITH ZERO ERRORS!`*

### Step 5: Launch CareerPilot AI
```bash
streamlit run app.py --server.port=8502
```
Open your browser to: **`http://localhost:8502`** (or `http://localhost:8501`).

---

## 🚀 Deployment to Streamlit Community Cloud

Deploy your live app in under 2 minutes for free:

1. Push your repository to GitHub (see [Push Instructions](#-how-to-push-to-github)).
2. Go to **[share.streamlit.io](https://share.streamlit.io)** and log in with GitHub.
3. Click **"New App"**.
4. Select your repository (`careerpilot-ai`), branch (`main`), and set Main file path to `app.py`.
5. *(Optional)* Under **Advanced settings &rarr; Secrets**, you can provide a default key if desired:
   ```toml
   # GROQ_API_KEY = "gsk_..."
   ```
6. Click **Deploy!** Your app will be live with a public URL like `https://careerpilot-ai.streamlit.app`.

---

## 📤 How to Push to GitHub

Run the following commands from your project root:

```powershell
# 1. Initialize git repository
git init

# 2. Stage all files (.venv is automatically ignored by .gitignore)
git add .

# 3. Create initial commit
git commit -m "feat: complete CareerPilot AI autonomous job matcher & resume intelligence agent"

# 4. Set default branch to main
git branch -M main

# 5. Link your remote repository
git remote add origin https://github.com/YOUR-USERNAME/careerpilot-ai.git

# 6. Push code to GitHub
git push -u origin main
```

---

## 🛠️ Troubleshooting & FAQ

#### Q1: "Model does not exist or you do not have access to it (404)"
* **Cause:** Groq periodically deprecates older model IDs (such as `llama-3.3-70b-versatile` or `llama-3.1-8b-instant`).
* **Fix:** CareerPilot automatically calls `client.models.list()` live and cascades to available models (`llama-4-scout`, `gpt-oss-120b`, `qwen3-32b`). Simply click **"⚡ Test Key"** in the sidebar to auto-sync your account's available models.

#### Q2: "Port 8501 is not available"
* **Cause:** Another local development server or background Streamlit instance is bound to port 8501.
* **Fix:** Launch on port 8502:
  ```powershell
  streamlit run app.py --server.port=8502
  ```

#### Q3: Windows Console `UnicodeEncodeError: 'charmap' codec can't encode...`
* **Cause:** Windows default `cp1252` encoding cannot print checkmark symbols (`✓`).
* **Fix:** `test_pipeline.py` includes `sys.stdout.reconfigure(encoding="utf-8")` to handle UTF-8 symbols cleanly on Windows terminals.

---

## 📄 License & Credits

* **License:** Distributed under the **MIT License**. See `LICENSE` for details.
* **AI Engine:** Powered by [Groq Cloud LPUs](https://groq.com) for ultra-low latency LLM inference.
* **Job Aggregators:** Integrated with open developer feeds from [Jobicy](https://jobicy.com), [Remotive](https://remotive.com), and [Arbeitnow](https://arbeitnow.com).

Developed with ❤️ as an autonomous talent intelligence agent.
