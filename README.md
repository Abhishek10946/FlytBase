# FlytBase Inbound BDR Agent

Takes one raw inbound lead email and runs an AI pipeline that gatekeeps and maps the persona,
qualifies with **SCUBA** (the framework FlytBase's own inbound team uses), researches the account
live with cited sources, drafts an adaptive outreach sequence, matches the most relevant
flytbase.com case study, recommends a go-to-market motion, and compiles an AE dossier.
Built for the FlytBase founding-BDR hackathon: the logic is inspectable end-to-end and nothing is
hard-coded.

## Architecture

Specialist agents share one lead-context object parsed from the email at runtime:

`0 Parse + Gatekeep → 1 SCUBA Qualify → 2 Live Research → 3 Email Sequence → 4 Case-Study Match → 5 GTM Motion → 6 AE Dossier`

- **No hard-coding.** Company name and referral source are extracted from the email (Stage 0) and
  flow downstream. The input box is editable — swap the company and the whole pipeline adapts.
- **Dynamic referral detection.** Stage 4 crawls the live sitemap for case studies AND always runs a
  site-restricted search on the referral source, so connections (e.g., a referring customer) are
  discovered, never assumed.
- **No fabricated data.** Stage 2 uses only live Tavily results; every claim ends with its source
  URL; gaps are labeled "No public data found."
- **Resilient by design.** LLM retries with rate-limit backoff and automatic model fallback,
  a JSON self-repair pass, parallel page fetches, and partial-failure orchestration (a failed stage
  is reported candidly; the dossier still compiles).
- **Inspectable.** A sidebar toggle reveals the exact system prompt each agent runs on; crawl and
  research evidence (URLs fetched) is displayed with every run.

## Aligned with FlytBase's real inbound motion

Design choices modeled on the team's public "AI in Action" session:

- **SCUBA qualification** (Scale · Clarity · Urgency · Budget · Authority) — the team's own
  framework, so Stage 1 output maps 1:1 onto their live process.
- **Gatekeeping + persona mapping** — Stage 0 filters junk (students, recruiters, spam) and
  classifies buyer vs partner, mirroring their automated screening.
- **Discovery emails for missing data** — Stage 3 targets the SCUBA gaps, the same move their
  system makes when qualification data is incomplete.
- **Partner routing** — Stage 5's Direct-AE vs Partner-led recommendation mirrors their one-click
  regional partner handoff.
- **Philosophy** — modular, replaceable single-purpose agents; outcomes over process
  (their "~80% efficiency, ship fast" principle).

Roadmap to match their stack fully: persist runs to Supabase as source of truth, push dossiers to a
Slack channel for human-in-the-loop review, and expose the agents over MCP.

The thought-process mind map lives at `docs/mindmap.mmd` — paste it into https://mermaid.live and
screenshot for the submission. The 5-minute video script is `docs/VIDEO_SCRIPT.md`.

## Quickstart (local)

```bash
pip install -r requirements.txt
cp .streamlit/secrets.toml.example .streamlit/secrets.toml   # paste your keys in
python smoke_test.py        # verifies keys, LLM, search, and the flytbase sitemap
python -m streamlit run app.py
```

Keys: Groq → https://console.groq.com · Tavily → https://tavily.com (both free tiers work).

## Demo cache (important for evaluators)

Click **▶ Run live pipeline** once locally — it writes `last_run.json`. **Commit that file.**
On the deployed app, **Load last saved run** then shows full results instantly, while
**Run live pipeline** proves everything is real.

## Deploy (Streamlit Community Cloud)

1. Push this repo to GitHub (`.gitignore` already keeps your secrets out).
2. https://share.streamlit.io → New app → select repo → main file `app.py`.
3. App **Settings → Secrets**, paste:
   ```toml
   GROQ_API_KEY = "your_key"
   TAVILY_API_KEY = "your_key"
   ```
4. Open the URL, click both buttons, confirm downloads work. Streamlit apps sleep when idle —
   open the URL to wake it shortly before submission.

If Groq ever decommissions the primary model, `agents.py` falls back automatically to the next
candidate in `MODEL_CANDIDATES`; you can also pin any current id from
https://console.groq.com/docs/models.

## Limitations (candor over polish)

- The website crawl is shallow (sitemap-listed pages, first ~1.4k chars each); JS-heavy pages may
  read poorly — the site-search fallback mitigates this.
- Each agent is a single LLM pass; there is no multi-step self-critique loop.
- Groq/Tavily free tiers rate-limit; retries help, but a heavy burst can still slow a run.
- Research is strictly public-data-only; sparse coverage appears as "No public data found" rather
  than invented facts.
