<div align="center">

# 🚁 FlytBase Inbound BDR Agent

### Raw inbound email in → AE-ready dossier out.
**An AI-native inbound pipeline that gatekeeps, qualifies with SCUBA, researches live with citations, and routes the deal — built in one day for the FlytBase Founding BDR Hackathon.**

![Python](https://img.shields.io/badge/Python-3.11+-111111?style=for-the-badge&logo=python&logoColor=FFC907)
![Streamlit](https://img.shields.io/badge/UI-Streamlit-111111?style=for-the-badge&logo=streamlit&logoColor=FFC907)
![Groq](https://img.shields.io/badge/LLM-Groq%20%C2%B7%20Llama%203.3%2070B-111111?style=for-the-badge)
![Tavily](https://img.shields.io/badge/Live%20Research-Tavily-111111?style=for-the-badge)
![SCUBA](https://img.shields.io/badge/Framework-SCUBA-FFC907?style=for-the-badge&labelColor=111111)

🔗 **[Live App → ADD-YOUR-STREAMLIT-URL-HERE](#)** · 🗺️ [Mind Map](docs/mindmap.mmd) · 🎬 [Video Script](docs/VIDEO_SCRIPT.md)

</div>

---

## ⚡ The pipeline

`Gatekeep → SCUBA Qualify → Live Research → Email Sequence → Case-Study Match → GTM Motion → AE Dossier`

| # | Agent | What it does |
|---|-------|--------------|
| 🛡️ **0** | **Gatekeeper + Parser** | Filters junk (students, recruiters, spam), maps **buyer vs partner** persona, extracts company · referral · use case · region **at runtime** |
| 🎯 **1** | **SCUBA Qualifier** | **S**cale · **C**larity · **U**rgency · **B**udget · **A**uthority — knowns with verbatim evidence quotes, unknowns with ready discovery questions, P1–P3 priority |
| 🔍 **2** | **Account Researcher** | 4 parallel live searches (filings & capex, investor letters, news, org structure). **Every claim ends with its source URL**; gaps say `No public data found` |
| ✉️ **3** | **Email Sequencer** | 3 adaptive emails (Day 0/3/7) that **target the missing SCUBA data**, each grounded in a concrete research finding |
| 📚 **4** | **Case-Study Matcher** | Live-crawls the flytbase.com sitemap **and always site-searches the referral source** → the referral connection is *discovered*, never hard-coded |
| 🧭 **5** | **GTM Recommender** | Direct AE vs Partner-led for the lead's region, reasoned from live partner pages |
| 📋 **6** | **AE Dossier** | A 60-second handoff: buyer context, SCUBA status, top-3 findings, case study, suggested next step |

---

## 🧠 Modeled on FlytBase's *real* inbound motion

Design choices come straight from the team's public **"AI in Action"** session — this isn't a generic BDR bot:

- 🤿 **SCUBA qualification** — the framework the FlytBase inbound team runs internally, so Stage 1 output maps **1:1 onto their live process**
- 🛡️ **Gatekeeping + persona mapping** — mirrors their automated junk screening and buyer/partner routing
- ✉️ **Discovery emails for missing data** — the exact move their system makes when qualification data is incomplete
- 🤝 **Partner routing** — Stage 5 mirrors their one-click regional partner handoff
- ⚙️ **Philosophy** — small, modular, *replaceable* agents; outcomes over process (their "~80% efficiency, ship fast" principle)

> [!NOTE]
> **Roadmap to their full stack:** persist runs to Supabase as source of truth, push dossiers to Slack for human-in-the-loop review, expose agents over MCP.

---

## 🗺️ Architecture

```mermaid
graph TD
    IN[/"Inbound email<br/>flytbase.com contact form"/] --> S0["Stage 0<br/>Lead Parser + Gatekeeper"]
    S0 --> GK{"Persona?<br/>buyer / partner / junk"}
    GK -->|"junk: student, recruiter, spam"| STOP["Pipeline stops<br/>(mirrors team's screening)"]
    GK -->|"buyer or partner"| S1["Stage 1<br/>SCUBA Qualifier<br/>Scale · Clarity · Urgency · Budget · Authority"]
    S0 --> S2["Stage 2<br/>Account Researcher"]
    S2 --> T[("Tavily search ×4<br/>filings · investor letters · news · org")]
    S1 --> S3["Stage 3<br/>Email Sequencer<br/>3 emails target the missing SCUBA data"]
    S2 --> S3
    S0 --> S4["Stage 4<br/>Case-Study Matcher"]
    S4 --> D{"sitemap.xml<br/>reachable?"}
    D -->|yes| C1["Crawl case-study URLs<br/>from live sitemap"]
    D -->|no| C2["site:flytbase.com<br/>search fallback"]
    S4 --> C3["Referral-source site search<br/>(always on → dynamic detection)"]
    S0 --> S5["Stage 5<br/>GTM Recommender<br/>Direct AE vs Partner-led"]
    S5 --> P1["Partner pages crawl"]
    S1 --> S6["Stage 6<br/>AE Dossier Compiler"]
    S2 --> S6
    S3 --> S6
    S4 --> S6
    S5 --> S6
    S6 --> O1[/"ae_handoff.md"/]
    S6 --> O2[/"full_report.md"/]
    S6 --> K[("last_run.json<br/>instant demo cache")]
    G["Groq LLM · one focused call per agent<br/>retries + model auto-fallback"] -.-> S0
    G -.-> S1
    G -.-> S2
    G -.-> S3
    G -.-> S4
    G -.-> S5
    G -.-> S6
```

---

## 🔒 Trust by construction

- **Zero hard-coding** — the input box is editable; swap the company and the whole pipeline adapts. Company & referral flow from the parsed email, never from constants. Paste a student inquiry → the gatekeeper stops the run.
- **Zero fabricated data** — research uses only live results; every claim carries its (URL); sparse coverage is labeled honestly.
- **Resilient** — LLM retries with backoff, automatic model fallback, a JSON self-repair pass, parallel fetches, and partial-failure orchestration: a dead stage is reported candidly and the dossier still compiles.
- **Inspectable** — a sidebar toggle reveals the **exact system prompt** behind every agent, plus crawl/research evidence (each URL fetched) with every run.

---

## 🚀 Quickstart

```bash
pip install -r requirements.txt
cp .streamlit/secrets.toml.example .streamlit/secrets.toml   # paste your keys
python smoke_test.py                                          # 10-sec preflight: keys · LLM · search · sitemap
python -m streamlit run app.py
```

🔑 Keys: [Groq](https://console.groq.com) · [Tavily](https://tavily.com) — both free tiers work.

> [!TIP]
> **Instant demo for evaluators:** run the live pipeline once — it writes `last_run.json`. Commit it. On the deployed app, **Load last saved run** shows full results in one click, while **▶ Run live pipeline** proves everything is real.

---

## ☁️ Deploy (Streamlit Community Cloud)

1. Push to GitHub (`.gitignore` keeps your secrets out — only `secrets.toml.example` is committed)
2. [share.streamlit.io](https://share.streamlit.io) → **New app** → this repo → main file `app.py`
3. **Settings → Secrets:**
   ```toml
   GROQ_API_KEY = "your_key"
   TAVILY_API_KEY = "your_key"
   ```
4. Open the URL, test both buttons. Streamlit apps sleep when idle — **open the URL to wake it before submission**.

> [!IMPORTANT]
> If Groq ever retires the primary model, `agents.py` auto-falls back to the next entry in `MODEL_CANDIDATES` — or pin any current id from [Groq's model list](https://console.groq.com/docs/models).

---

## 📁 Repo map

```text
flytbase-bdr-final/
├── app.py                  # Streamlit UI + partial-failure-aware orchestration
├── agents.py               # 7 agent functions · retries · model fallback · parallel fetch
├── prompts.py              # every agent's "skill file" — the inspectable logic layer
├── smoke_test.py           # 10-second preflight check
├── last_run.json           # committed demo cache → instant results
├── docs/
│   ├── mindmap.mmd         # thought-process diagram (rendered above)
│   └── VIDEO_SCRIPT.md     # 5-minute walkthrough script
└── .streamlit/
    ├── config.toml         # neo-brutalist theme (matches the hackathon portal)
    └── secrets.toml.example
```

---

## ⚠️ Limitations — candor over polish

- Shallow crawl (sitemap-listed pages, first ~1.4k chars); JS-heavy pages read poorly — the search fallback mitigates
- One LLM pass per agent; no multi-step self-critique loop
- Free-tier Groq/Tavily rate limits can slow a heavy run despite retries
- Public-data-only research — thin coverage shows as `No public data found`, never invented facts

<div align="center">

**Built by Abhishek Gorane** · COEP Technological University, Pune
*One day · one email in · one dossier out* 🚁

</div>
