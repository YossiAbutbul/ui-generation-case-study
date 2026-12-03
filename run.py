"""Runs the generation step of the case study and logs every call in full.

Usage:
    Put the key in .env (ANTHROPIC_API_KEY=...). .env is git-ignored and is never written to any log.
    python run.py                        # all models x scenarios x approaches x runs (skips runs that already exist)
    python run.py --models claude-sonnet-5-5 --scenarios s2_insurance --approaches B1,B2 --runs 1

Output per run: runs/<model>/<scenario>/<approach>/run<k>/
    request.json   exact request body sent to the API (no key)
    response.json  full API response
    meta.json      timestamps, latency, model, usage, cost, SDK/Python versions, request id
    output.html    the page that is tested (for B: the renderer page with the JSON embedded)
    output.json    B only: the JSON returned by the model
"""
import argparse, json, os, platform, re, shutil, sys, time
from datetime import datetime, timezone

import anthropic
import config

ROOT = os.path.dirname(os.path.abspath(__file__))

def load_env():
    """Reads KEY=VALUE lines from .env into os.environ (does not override variables already set)."""
    p = os.path.join(ROOT, ".env")
    if not os.path.exists(p): return
    for line in open(p, encoding="utf-8"):
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line: continue
        k, v = line.split("=", 1)
        os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))

read = lambda *p: open(os.path.join(ROOT, *p), encoding="utf-8").read()

def build_prompt(scenario, approach):
    text = read("prompts", f"{approach}.md")
    text = text.replace("{SPEC}", read("scenarios", f"{scenario}.md"))
    text = text.replace("{CONTRACT}", read("scenarios", "contract.md"))
    text = text.replace("{DOCS}", read("lib", "ds_docs.md"))
    return text

def build_request(model, scenario, approach):
    output_config = {"effort": config.EFFORT}
    if approach in ("B1", "B2"):
        schema = json.loads(read("schemas", f"{approach.lower()}.json"))
        output_config["format"] = {"type": "json_schema", "schema": schema}
    return {
        "model": model,
        "max_tokens": config.MAX_TOKENS,
        "system": read("prompts", "system.md").strip(),
        "messages": [{"role": "user", "content": build_prompt(scenario, approach)}],
        "output_config": output_config,
    }

def cost(model, usage):
    inp = (usage.get("input_tokens") or 0) + (usage.get("cache_read_input_tokens") or 0) \
          + (usage.get("cache_creation_input_tokens") or 0)
    out = usage.get("output_tokens") or 0
    pin, pout = config.PRICES[model]
    return round(inp / 1e6 * pin + out / 1e6 * pout, 6)

def extract_html(text):
    m = re.search(r"```html\s*(.*?)```", text, re.S | re.I)
    if m: return m.group(1).strip()
    m = re.search(r"(<!DOCTYPE html.*</html>)", text, re.S | re.I)
    return m.group(1).strip() if m else None

B_PAGE = """<!DOCTYPE html>
<html lang="he" dir="rtl"><head><meta charset="utf-8"><title>{title}</title></head>
<body><div id="app"></div>
<script src="ds.js"></script><script src="renderer.js"></script>
<script>renderConfig({config}, document.getElementById('app'));</script>
</body></html>"""

def run_one(client, model, scenario, approach, k):
    out_dir = os.path.join(ROOT, "runs", model, scenario, approach, f"run{k}")
    if os.path.exists(os.path.join(out_dir, "meta.json")):
        print(f"skip  {model} {scenario} {approach} run{k} (exists)"); return
    os.makedirs(out_dir, exist_ok=True)
    req = build_request(model, scenario, approach)
    json.dump(req, open(os.path.join(out_dir, "request.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=2)

    started = datetime.now(timezone.utc)
    t0 = time.perf_counter()
    raw = client.messages.with_raw_response.create(**req)
    latency = time.perf_counter() - t0
    resp = raw.parse()
    data = resp.model_dump()
    json.dump(data, open(os.path.join(out_dir, "response.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=2)

    text = "".join(b.text for b in resp.content if b.type == "text")
    status, page = "ok", None
    if resp.stop_reason not in ("end_turn", "stop_sequence"):
        status = f"stop_reason:{resp.stop_reason}"
    if approach in ("B1", "B2"):
        try:
            cfg = json.loads(text)
            json.dump(cfg, open(os.path.join(out_dir, "output.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=2)
            page = B_PAGE.format(title=cfg.get("title", ""), config=json.dumps(cfg, ensure_ascii=False))
            shutil.copy(os.path.join(ROOT, "lib", "renderer.js"), out_dir)
        except Exception as e:
            status = f"invalid_json:{e}"
    else:
        page = extract_html(text)
        if page is None: status = "no_html"
    if approach in ("B1", "B2", "C"):
        shutil.copy(os.path.join(ROOT, "lib", "ds.js"), out_dir)
    if page is not None:
        open(os.path.join(out_dir, "output.html"), "w", encoding="utf-8").write(page)

    usage = data.get("usage") or {}
    meta = {
        "model": model, "scenario": scenario, "approach": approach, "run": k, "status": status,
        "started_utc": started.isoformat(), "latency_s": round(latency, 2),
        "model_requested": model, "model_returned": resp.model,
        "effort": config.EFFORT, "max_tokens": config.MAX_TOKENS,
        "sampling": "defaults (temperature/top_p/top_k not sent)",
        "stop_reason": resp.stop_reason, "usage": usage, "cost_usd": cost(model, usage),
        "generated_text_chars": len(text), "generated_text_lines": text.count("\n") + 1,
        "request_id": raw.headers.get("request-id"),
        "sdk": anthropic.__version__, "python": platform.python_version(), "os": platform.platform(),
    }
    json.dump(meta, open(os.path.join(out_dir, "meta.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    print(f"done  {model} {scenario} {approach} run{k}  {status}  {latency:.1f}s  ${meta['cost_usd']}")

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--models", default=",".join(config.MODELS))
    ap.add_argument("--scenarios", default=",".join(config.SCENARIOS))
    ap.add_argument("--approaches", default=",".join(config.APPROACHES))
    ap.add_argument("--runs", type=int, default=config.RUNS)
    a = ap.parse_args()
    load_env()
    if not os.environ.get("ANTHROPIC_API_KEY"):
        sys.exit("ANTHROPIC_API_KEY is missing: put it in .env (see .env.example)")
    client = anthropic.Anthropic(max_retries=5, timeout=900)   # retries only transport/API errors, never model output; explicit timeout (SDK requires one for max_tokens=32000 without streaming)
    for m in a.models.split(","):
        for k in range(1, a.runs + 1):             # interleave: run k of every condition before run k+1
            for s in a.scenarios.split(","):
                for ap_ in a.approaches.split(","):
                    run_one(client, m, s, ap_, k)

if __name__ == "__main__":
    main()
