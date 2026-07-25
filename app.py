import os, json, time
import streamlit as st
import agents as A
import prompts as P

st.set_page_config(page_title="FlytBase Inbound BDR Agent", layout="wide")
CACHE = "last_run.json"

NEOBRUTAL_CSS = """<style>
@import url('https://fonts.googleapis.com/css2?family=Space+Grotesk:wght@500;700&family=Space+Mono:wght@400;700&display=swap');

html, body, .stApp { background-color:#F4EFE3 !important; color:#111 !important; }
.stApp { background-image: radial-gradient(rgba(0,0,0,.09) 1px, transparent 1px); background-size: 24px 24px; }
html, body, p, li, label, textarea, input, .stMarkdown { font-family:'Space Mono', monospace !important; }
h1, h2, h3 { font-family:'Space Grotesk', sans-serif !important; font-weight:700 !important;
             letter-spacing:-0.02em; color:#111 !important; }

[data-testid="stSidebar"] { background:#F7F2E6 !important; border-right:2px solid #111; }

.stButton > button, [data-testid="stDownloadButton"] > button {
  background:#FFC907 !important; color:#111 !important; font-family:'Space Mono',monospace !important;
  font-weight:700 !important; border:2px solid #111 !important; border-radius:10px !important;
  box-shadow:4px 4px 0 #111 !important; transition:all .08s ease-in-out; }
.stButton > button:hover, [data-testid="stDownloadButton"] > button:hover {
  transform:translate(2px,2px); box-shadow:2px 2px 0 #111 !important; background:#FFD84D !important; }
.stButton > button:active { transform:translate(4px,4px); box-shadow:0 0 0 #111 !important; }

[data-testid="stExpander"] { background:#FBF8EF !important; border:2px solid #111 !important;
  border-radius:12px !important; box-shadow:5px 5px 0 #111; margin-bottom:1rem; }
[data-testid="stExpander"] summary { font-family:'Space Grotesk',sans-serif !important;
  font-weight:700 !important; font-size:1.02rem !important; }
[data-testid="stExpander"] [data-testid="stExpander"] { box-shadow:3px 3px 0 #111; }

.stTextArea textarea { background:#FFFDF6 !important; border:2px solid #111 !important;
  border-radius:10px !important; box-shadow:4px 4px 0 #111; }

[data-testid="stAlert"], [data-testid="stStatus"] { background:#FBF8EF !important; border:2px solid #111 !important;
  border-radius:10px !important; box-shadow:4px 4px 0 #111; }

hr { border:none; border-top:2px solid #111; }
code, pre { border:1.5px solid #111; border-radius:8px; }
</style>"""
st.markdown(NEOBRUTAL_CSS, unsafe_allow_html=True)

st.markdown(
    '<div style="display:flex;align-items:center;gap:.6rem;margin:.2rem 0 .4rem 0;">'
    '<span style="width:12px;height:12px;background:#2EA84F;display:inline-block;border:2px solid #111;"></span>'
    '<span style="font-family:\'Space Mono\',monospace;letter-spacing:.18em;font-weight:700;font-size:.8rem;">'
    'LIVE SYSTEM</span>'
    '<span style="margin-left:auto;background:#FFC907;border:2px solid #111;border-radius:8px;'
    'box-shadow:3px 3px 0 #111;padding:.15rem .7rem;font-family:\'Space Mono\',monospace;'
    'font-weight:700;font-size:.8rem;">GATEKEEPER + 6-STAGE PIPELINE</span></div>',
    unsafe_allow_html=True)
st.title("FlytBase Inbound BDR Agent")
st.caption("Paste any inbound lead email. A gatekeeper screens junk and maps the persona, then specialist agents "
           "qualify with SCUBA — the framework FlytBase's own inbound team runs — research live with cited sources, "
           "draft adaptive outreach, match a flytbase.com case study, recommend a GTM motion, and compile an AE dossier. "
           "Nothing is hard-coded — company and referral are extracted from the email at runtime.")

if not A.has_keys():
    st.error("Missing GROQ_API_KEY and/or TAVILY_API_KEY. Add them to .streamlit/secrets.toml or export as env vars.")
    st.stop()

with st.sidebar:
    st.header("BDR Agent")
    with st.expander("How it works"):
        st.markdown(
            "**Specialist agents share one lead-context object** parsed from the email at runtime — mirroring "
            "FlytBase's real inbound motion:\n\n"
            "0. Parse + **gatekeep** (junk filtered, buyer/partner persona mapped) → 1. **SCUBA** qualification "
            "(Scale · Clarity · Urgency · Budget · Authority — the team's own framework) → 2. Live research "
            "(Tavily, every claim cited) → 3. 3-email sequence targeting the missing SCUBA data → "
            "4. flytbase.com crawl + case-study match → 5. GTM motion (Direct AE vs Partner-led) → "
            "6. AE dossier.\n\n"
            "The case-study matcher crawls the live sitemap with a site-search fallback, and **always** runs a "
            "site search on the referral source so the connection is detected dynamically, never hard-coded.")
    st.caption(f"LLM: {A.current_model()} (Groq) · Search: Tavily")
    show_prompts = st.toggle("Inspect agent prompts", help="Show the exact system prompt each agent runs on")
    st.divider()
    if st.button("Load last saved run"):
        if os.path.exists(CACHE):
            st.session_state["run"] = json.load(open(CACHE))
        else:
            st.warning("No saved run yet — run the live pipeline once.")


def render_qualification(q):
    if not q:
        return "_Stage 1 unavailable._"
    lines = [f"**Framework:** {q.get('framework', 'MEDDPICC')}  ",
             f"_{q.get('why_framework', '')}_", "", "**Knowns**"]
    any_known = False
    for k, v in (q.get("knowns") or {}).items():
        if v:
            any_known = True
            val = v.get("value", "") if isinstance(v, dict) else v
            ev = v.get("evidence_quote", "") if isinstance(v, dict) else ""
            lines.append(f"- **{k.replace('_', ' ').title()}:** {val}" + (f"  — _\u201c{ev}\u201d_" if ev else ""))
    if not any_known:
        lines.append("- _None established from the email alone._")
    lines += ["", "**Unknowns to discover**"]
    for un in q.get("unknowns") or []:
        lines.append(f"- **{un.get('item', '')}** — {un.get('why_it_matters', '')}  \n"
                     f"  ↳ _Ask:_ {un.get('discovery_question', '')}")
    lines += ["", f"**Fit score:** {q.get('fit_score_10', '?')}/10 · **Priority:** {q.get('priority', '?')}",
              f"{q.get('scoring_reasoning', '')}"]
    return "\n".join(lines)


def _evidence(pages, label):
    if pages:
        st.caption(label)
        for p in pages:
            st.markdown(f"- [{p.get('title') or p['url']}]({p['url']})" + ("" if p.get("text") else " _(unreadable)_"))


def _prompt_box(label, const):
    if show_prompts:
        with st.expander(f"🔍 Agent prompt — {label}"):
            st.code(const)


def render(run):
    if run.get("errors"):
        st.warning("Candor note — some stages had issues: " +
                   " · ".join(f"**{k}**: {v}" for k, v in run["errors"].items()))
    if run.get("timings"):
        st.caption("Stage timings (s): " + " · ".join(f"{k} {v}" for k, v in run["timings"].items()) +
                   (f" · total {run.get('total_s', '?')}" if run.get("total_s") else ""))

    with st.expander("Stage 0 — Parsed lead context", expanded=True):
        st.json(run.get("lead") or {})
        _prompt_box("Parser", P.PARSE_P)
    with st.expander("Stage 1 — SCUBA Qualification", expanded=True):
        st.markdown(render_qualification(run.get("qual")))
        if run.get("qual"):
            with st.expander("Raw qualification JSON"):
                st.json(run["qual"])
        _prompt_box("Qualifier", P.QUALIFY_P)
    with st.expander("Stage 2 — Account Research Brief (live, cited)", expanded=True):
        st.markdown(run.get("brief") or "_Stage 2 unavailable._")
        if run.get("sources"):
            with st.expander(f"Sources consulted ({len(run['sources'])})"):
                for s in run["sources"]:
                    st.markdown(f"- {s}")
        _prompt_box("Researcher", P.RESEARCH_P)
    with st.expander("Stage 3 — Adaptive Email Sequence", expanded=True):
        st.markdown(run.get("seq") or "_Stage 3 unavailable._")
        _prompt_box("Sequencer", P.SEQUENCE_P)
    with st.expander("Stage 4 — Case Study Match (live crawl)", expanded=True):
        st.markdown(run.get("case") or "_Stage 4 unavailable._")
        _evidence(run.get("case_pages"), "Crawl evidence — candidate pages fetched live:")
        _prompt_box("Case-study matcher", P.CASESTUDY_P)
    with st.expander("Stage 5 — Go-To-Market Motion", expanded=True):
        st.markdown(run.get("gtm") or "_Stage 5 unavailable._")
        _evidence(run.get("gtm_pages"), "Partner pages read live:")
        _prompt_box("GTM recommender", P.GTM_P)
    with st.expander("Stage 6 — AE Handoff Summary", expanded=True):
        st.markdown(run.get("handoff") or "_Stage 6 unavailable._")
        _prompt_box("Handoff compiler", P.HANDOFF_P)

    if run.get("handoff"):
        st.download_button("⬇ Download ae_handoff.md", run["handoff"], "ae_handoff.md")
    full = "\n\n---\n\n".join([
        "# FlytBase Inbound BDR — Full Pipeline Report",
        "## Stage 0 — Lead\n```json\n" + json.dumps(run.get("lead") or {}, indent=2) + "\n```",
        "## Stage 1 — Qualification\n" + render_qualification(run.get("qual")),
        "## Stage 2 — Research\n" + (run.get("brief") or "_unavailable_"),
        "## Stage 3 — Email Sequence\n" + (run.get("seq") or "_unavailable_"),
        "## Stage 4 — Case Study\n" + (run.get("case") or "_unavailable_"),
        "## Stage 5 — GTM\n" + (run.get("gtm") or "_unavailable_"),
        "## Stage 6 — AE Handoff\n" + (run.get("handoff") or "_unavailable_")])
    st.download_button("⬇ Download full_report.md", full, "full_report.md")


email = st.text_area("Inbound lead email", P.SAMPLE_EMAIL, height=220)

if st.button("▶ Run live pipeline", type="primary"):
    run = {"timings": {}, "errors": {}}
    t_all = time.time()

    def timed(name, label, fn, *args):
        t0 = time.time()
        try:
            with st.status(label):
                out = fn(*args)
            run["timings"][name] = round(time.time() - t0, 1)
            return out
        except Exception as e:
            run["timings"][name] = round(time.time() - t0, 1)
            run["errors"][name] = str(e)
            st.error(f"{label} failed: {e}")
            return None

    lead = timed("parse", "Stage 0 — Parsing lead + gatekeeping", A.parse_lead, email)
    if lead is None:
        st.error("Cannot continue without a parsed lead. Fix the error above and re-run.")
    elif str(lead.get("lead_type", "")).lower() == "junk":
        run["lead"] = lead
        run["errors"]["gatekeeper"] = ("classified as junk/non-buyer — downstream stages skipped, "
                                       "mirroring the screening step FlytBase's inbound team automates")
        st.warning("🛑 Gatekeeper: this lead was classified as junk/non-buyer "
                   f"({lead.get('persona_reason', 'no commercial intent detected')}). Pipeline stopped.")
        try:
            json.dump(run, open(CACHE, "w"), indent=2)
        except Exception:
            pass
        st.session_state["run"] = run
    else:
        run["lead"] = lead
        run["qual"] = timed("qualify", "Stage 1 — SCUBA qualification", A.qualify, lead, email)
        res = timed("research", "Stage 2 — Deep account research", A.research, lead)
        if res:
            run["brief"], run["sources"] = res
        if run.get("qual") and run.get("brief"):
            run["seq"] = timed("sequence", "Stage 3 — Email sequence", A.sequence, lead, run["qual"], run["brief"])
        else:
            run["errors"]["sequence"] = "skipped — requires Stage 1 and Stage 2 outputs"
        cs = timed("case_study", "Stage 4 — Case study match (crawling flytbase.com)", A.case_study, lead)
        if cs:
            run["case"], run["case_pages"] = cs
        gm = timed("gtm", "Stage 5 — GTM motion", A.gtm, lead)
        if gm:
            run["gtm"], run["gtm_pages"] = gm
        run["handoff"] = timed(
            "handoff", "Stage 6 — AE handoff", A.handoff, lead,
            run.get("qual") or {"status": "[Stage 1 failed — qualification unavailable]"},
            run.get("brief") or "[Stage 2 failed — no research available]",
            run.get("seq") or "[Stage 3 unavailable]",
            run.get("case") or "[Stage 4 unavailable]",
            run.get("gtm") or "[Stage 5 unavailable]")
        run["total_s"] = round(time.time() - t_all, 1)
        try:
            json.dump(run, open(CACHE, "w"), indent=2)
        except Exception:
            pass
        st.session_state["run"] = run

if "run" in st.session_state:
    render(st.session_state["run"])
