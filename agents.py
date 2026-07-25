import os, json, re, time, requests
from concurrent.futures import ThreadPoolExecutor
from bs4 import BeautifulSoup
from groq import Groq
from tavily import TavilyClient
import prompts as P

# If the primary model is ever decommissioned, the next candidate is tried automatically.
MODEL_CANDIDATES = ["llama-3.3-70b-versatile", "llama-3.1-8b-instant"]
_model_idx = 0
HEADERS = {"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 FlytBaseBDR/2.0"}
SITEMAP = "https://www.flytbase.com/sitemap.xml"
CASE_PAT = re.compile(r"case-stud|customer|success", re.I)
PARTNER_PAT = re.compile(r"partner", re.I)

_groq_client = None
_tavily_client = None


def _key(name):
    try:
        import streamlit as st
        if name in st.secrets:
            return st.secrets[name]
    except Exception:
        pass
    return os.environ.get(name)


def has_keys():
    return bool(_key("GROQ_API_KEY")) and bool(_key("TAVILY_API_KEY"))


def current_model():
    return MODEL_CANDIDATES[_model_idx]


def _groq():
    global _groq_client
    if _groq_client is None:
        _groq_client = Groq(api_key=_key("GROQ_API_KEY"))
    return _groq_client


def _tavily():
    global _tavily_client
    if _tavily_client is None:
        _tavily_client = TavilyClient(api_key=_key("TAVILY_API_KEY"))
    return _tavily_client


def llm(system, user, temperature=0.2):
    """One LLM call with retry, rate-limit backoff, and model auto-fallback."""
    global _model_idx
    last = None
    for attempt in range(4):
        try:
            r = _groq().chat.completions.create(
                model=MODEL_CANDIDATES[_model_idx], temperature=temperature,
                messages=[{"role": "system", "content": system},
                          {"role": "user", "content": user}])
            return r.choices[0].message.content
        except Exception as e:
            last, msg = e, str(e).lower()
            if any(w in msg for w in ("decommission", "deprecated", "not found", "does not exist")) \
                    and "model" in msg and _model_idx < len(MODEL_CANDIDATES) - 1:
                _model_idx += 1
                continue
            time.sleep(3 * (attempt + 1) if ("rate" in msg or "429" in msg or "overload" in msg) else 1)
    raise RuntimeError(f"LLM call failed after retries: {last}")


def search(q, n=5):
    """Tavily search; auth errors raise, transient errors degrade to []."""
    for attempt in range(2):
        try:
            res = _tavily().search(query=q, max_results=n)
            return [{"title": r.get("title", ""), "url": r.get("url", ""),
                     "content": r.get("content", "")} for r in res.get("results", [])]
        except Exception as e:
            msg = str(e).lower()
            if "401" in msg or "unauthorized" in msg or "invalid api key" in msg:
                raise RuntimeError("Tavily auth failed — check TAVILY_API_KEY") from e
            if attempt == 0:
                time.sleep(3)
    return []


def to_json(text, repair=True):
    """Parse LLM output as JSON; one self-repair pass if malformed."""
    def _extract(t):
        t = re.sub(r"```(?:json)?", "", t)
        i, j = t.find("{"), t.rfind("}")
        return json.loads(t[i:j + 1])
    try:
        return _extract(text)
    except Exception:
        if not repair:
            raise
        fixed = llm("You convert text into strictly valid JSON. Return ONLY the corrected JSON object, nothing else.",
                    text[:8000], temperature=0)
        return _extract(fixed)


def pmap(fn, items, workers=6):
    if not items:
        return []
    with ThreadPoolExecutor(max_workers=min(workers, len(items))) as ex:
        return list(ex.map(fn, items))


def fetch_text(url, limit=1400):
    try:
        r = requests.get(url, headers=HEADERS, timeout=10)
        soup = BeautifulSoup(r.text, "html.parser")
        for t in soup(["script", "style", "noscript"]):
            t.decompose()
        title = soup.title.get_text(strip=True) if soup.title else url
        return title, soup.get_text(" ", strip=True)[:limit]
    except Exception:
        return url, ""


def _sitemap_urls():
    try:
        r = requests.get(SITEMAP, headers=HEADERS, timeout=10)
        locs = [u.strip() for u in re.findall(r"<loc>\s*(.*?)\s*</loc>", r.text)]
        nested = [u for u in locs if u.endswith(".xml")]
        if nested:
            def grab(sm):
                try:
                    rr = requests.get(sm, headers=HEADERS, timeout=10)
                    return re.findall(r"<loc>\s*(.*?)\s*</loc>", rr.text)
                except Exception:
                    return []
            locs = [u.strip() for chunk in pmap(grab, nested[:6]) for u in chunk]
        return [u for u in locs if u.startswith("http")]
    except Exception:
        return []


# ---------- Stage 0: parse ----------
def parse_lead(email_text):
    return to_json(llm(P.PARSE_P, email_text))


# ---------- Stage 1: qualify ----------
def qualify(lead, email_text):
    u = f"LEAD:\n{json.dumps(lead, indent=2)}\n\nRAW EMAIL:\n{email_text}"
    return to_json(llm(P.QUALIFY_P, u))


# ---------- Stage 2: research ----------
def research(lead):
    company = lead.get("company", "") or ""
    use_case = lead.get("use_case", "") or ""
    queries = [
        f"{company} annual report capex technology investment",
        f"{company} investor letter strategic priorities",
        f"{company} {use_case} news",
        f"{company} operations leadership organizational structure",
    ]
    hit_lists = pmap(lambda q: search(q, 5), queries, workers=4)
    blocks, sources = [], []
    for hits in hit_lists:
        for h in hits:
            if h["url"]:
                sources.append(h["url"])
                blocks.append(f"SOURCE: {h['url']}\nTITLE: {h['title']}\n{h['content']}")
    sources = list(dict.fromkeys(sources))
    u = f"LEAD:\n{json.dumps(lead, indent=2)}\n\nSOURCES:\n" + "\n\n".join(blocks)
    brief = llm(P.RESEARCH_P, u)
    return brief, sources


# ---------- Stage 3: sequence ----------
def sequence(lead, qual_json, brief_md):
    u = (f"LEAD:\n{json.dumps(lead, indent=2)}\n\n"
         f"QUALIFICATION (with unknowns):\n{json.dumps(qual_json, indent=2)}\n\n"
         f"RESEARCH BRIEF:\n{brief_md}")
    return llm(P.SEQUENCE_P, u)


# ---------- Stage 4: case study ----------
def _candidate_urls(lead):
    urls = [u for u in _sitemap_urls() if CASE_PAT.search(u)][:12]
    extra = search(f"site:flytbase.com case study {lead.get('use_case', '')}", 6)
    ref = lead.get("referral_source")
    if ref:  # referral is ALWAYS searched so the connection is found dynamically
        extra += search(f"site:flytbase.com {ref}", 4)
    merged, seen = [], set()
    for u in urls + [h["url"] for h in extra if h.get("url")]:
        if u not in seen and "flytbase.com" in u:
            seen.add(u)
            merged.append(u)
    return merged[:8]


def case_study(lead):
    urls = _candidate_urls(lead)

    def grab(u):
        t, x = fetch_text(u, 1400)
        return {"url": u, "title": t, "text": x}
    pages = pmap(grab, urls)
    readable = [p for p in pages if p["text"]]
    payload = f"LEAD:\n{json.dumps(lead, indent=2)}\n\nCANDIDATES:\n{json.dumps(readable, indent=2)}"
    md = llm(P.CASESTUDY_P, payload)
    return md, pages


# ---------- Stage 5: GTM ----------
def gtm(lead):
    urls = [u for u in _sitemap_urls() if PARTNER_PAT.search(u)][:4]
    if not urls:
        urls = [h["url"] for h in search(f"site:flytbase.com partners {lead.get('region', '')}", 4) if h.get("url")]

    def grab(u):
        t, x = fetch_text(u, 1000)
        return {"url": u, "title": t, "text": x}
    pages = pmap(grab, urls)
    readable = [p for p in pages if p["text"]]
    payload = f"LEAD:\n{json.dumps(lead, indent=2)}\n\nPARTNER PAGES:\n{json.dumps(readable, indent=2)}"
    md = llm(P.GTM_P, payload)
    return md, pages


# ---------- Stage 6: handoff ----------
def handoff(lead, qual, brief, seq, case_md, gtm_md):
    payload = (f"LEAD:\n{json.dumps(lead, indent=2)}\n\n"
               f"QUALIFICATION:\n{json.dumps(qual, indent=2)}\n\n"
               f"RESEARCH BRIEF:\n{brief}\n\n"
               f"EMAIL SEQUENCE:\n{seq}\n\n"
               f"CASE STUDY MATCH:\n{case_md}\n\n"
               f"GTM RECOMMENDATION:\n{gtm_md}")
    return llm(P.HANDOFF_P, payload)
