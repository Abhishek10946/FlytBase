"""Run `python smoke_test.py` before deploying. Verifies keys, LLM, search, and the flytbase sitemap."""
import os

try:  # load .streamlit/secrets.toml into env if present
    import tomllib
    p = ".streamlit/secrets.toml"
    if os.path.exists(p):
        with open(p, "rb") as f:
            for k, v in tomllib.load(f).items():
                os.environ.setdefault(k, str(v))
except Exception:
    pass

import agents as A

assert A.has_keys(), "Keys missing: set GROQ_API_KEY and TAVILY_API_KEY (env or .streamlit/secrets.toml)"
print("Keys ......... OK")
print("LLM ..........", A.llm("Reply with exactly: OK", "ping").strip()[:10], f"(model: {A.current_model()})")
print("Tavily .......", len(A.search("FlytBase drone autonomy", 2)), "results")
print("Sitemap ......", len(A._sitemap_urls()), "URLs found on flytbase.com")
print("\nSMOKE OK — safe to run `streamlit run app.py` and deploy.")
