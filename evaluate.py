"""Runs the pre-registered tests on every generated UI and computes the metrics.

Usage:
    python evaluate.py              # tests every run in runs/ that has no results.json yet
    python evaluate.py --force      # re-test everything
    python evaluate.py --catalog    # only writes results/test_catalog.md (appendix table)
    python evaluate.py --runs-dir selftest/runs --results-dir selftest/results   # the checker self-test
Outputs:
    runs/.../results.json           per-run test results
    results/runs.csv                one row per run with all metrics
    results/summary.md              aggregated tables (mean and range over runs)
    results/test_catalog.md         every test: id, requirement, input, expected output, success condition
"""
import argparse, csv, glob, json, os, statistics, sys, traceback
from decimal import Decimal, ROUND_HALF_UP
from playwright.sync_api import sync_playwright

ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(ROOT, "tests"))
import config, catalog, repro, platform
from engine import UI, date_mock

REQ_CATS = ("S", "A", "V", "B")
CONFORM_SEL = "form,input,select,textarea,button,label,h1,h2,h3,h4,h5,h6,fieldset,legend"

def run_tests(browser, html_path, sc):
    url = "file://" + os.path.abspath(html_path)
    results, console = [], []
    for t in catalog.catalog(sc):
        ctx = browser.new_context(locale="he-IL")
        ctx.add_init_script(date_mock(config.FIXED_TODAY))
        page = ctx.new_page(); page.set_default_timeout(3000)
        page.on("pageerror", lambda e: console.append(str(e)))
        try:
            page.goto(url); page.wait_for_load_state("load")
            checks = t["fn"](UI(page))
            err = None
        except Exception as e:
            checks, err = [], f"{type(e).__name__}: {str(e).splitlines()[0][:200]}"
        ok = err is None and len(checks) > 0 and all(c["pass"] for c in checks)
        results.append({k: t[k] for k in ("id", "req", "cat", "desc")} | {"pass": ok, "error": err, "checks": checks})
        ctx.close()
    # library conformity, measured on the loaded page
    ctx = browser.new_context(); ctx.add_init_script(date_mock(config.FIXED_TODAY))
    page = ctx.new_page(); page.goto(url)
    total, lib = page.evaluate(f"""() => {{
        const els = [...document.querySelectorAll('{CONFORM_SEL}')];
        return [els.length, els.filter(e => e.hasAttribute('data-ds')).length]; }}""")
    ctx.close()
    return results, {"elements": total, "library_elements": lib}, sorted(set(console))

def metrics(results, conform, approach):
    req = [r for r in results if r["cat"] in REQ_CATS]
    # full precision: the summary averages these, and rounding here first would round twice
    rate = lambda xs: sum(r["pass"] for r in xs) / len(xs) if xs else None
    reqs = {}
    for r in req:
        for q in r["req"].split(","): reqs.setdefault(q, []).append(r["pass"])
    u_checks = [c for r in results if r["cat"] == "U" for c in r["checks"]]
    return {
        "compliance": rate(req),
        "violation": sum(not all(v) for v in reqs.values()) / len(reqs) if reqs else None,
        "unrequested": sum(not c["pass"] for c in u_checks) / len(u_checks) if u_checks else 1.0,
        "structural": rate([r for r in results if r["cat"] in ("S", "A")]),
        "semantic": rate([r for r in results if r["cat"] == "V"]),
        "behavioral": rate([r for r in results if r["cat"] == "B"]),
        "library_conformity": (conform["library_elements"] / conform["elements"]
                               if approach in ("B1", "B2", "C") and conform["elements"] else None),
        "tests_passed": sum(r["pass"] for r in results), "tests_total": len(results),
    }

def failed_generation(sc):
    res = [{k: t[k] for k in ("id", "req", "cat", "desc")} | {"pass": False, "error": "no output", "checks": []}
           for t in catalog.catalog(sc)]
    return res

EVAL_ENV = {}
RUNS_DIR = os.path.join(ROOT, "runs")
RESULTS_DIR = os.path.join(ROOT, "results")

def evaluate_all(force):
    rows = []
    run_dirs = sorted(glob.glob(os.path.join(RUNS_DIR, "*", "*", "*", "run*")))
    with sync_playwright() as p:
        browser = p.chromium.launch()
        EVAL_ENV.update({"Python": platform.python_version(), "Chromium": browser.version,
                         "Playwright": __import__("importlib.metadata").metadata.version("playwright"),
                         "axe-core": json.load(open(os.path.join(ROOT, "node_modules", "axe-core", "package.json")))["version"],
                         "OS": platform.platform()})
        for d in run_dirs:
            meta_p = os.path.join(d, "meta.json")
            if not os.path.exists(meta_p): continue
            meta = json.load(open(meta_p, encoding="utf-8"))
            sc, ap = meta["scenario"], meta["approach"]
            model = meta.get("model") or meta.get("model_requested") or os.path.basename(os.path.dirname(os.path.dirname(os.path.dirname(d))))
            res_p = os.path.join(d, "results.json")
            if os.path.exists(res_p) and not force:
                out = json.load(open(res_p, encoding="utf-8"))
                out["metrics"] = metrics(out["results"], out["conformity"], ap)  # from the stored pass/fail, not the stored rounded values
            else:
                html = os.path.join(d, "output.html")
                if os.path.exists(html):
                    res, conform, console = run_tests(browser, html, sc)
                else:
                    res, conform, console = failed_generation(sc), {"elements": 0, "library_elements": 0}, []
                out = {"results": res, "conformity": conform, "page_errors": console,
                       "metrics": metrics(res, conform, ap)}
                json.dump(out, open(res_p, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
                print(f"tested {model} {sc} {ap} run{meta['run']}: {out['metrics']['tests_passed']}/{out['metrics']['tests_total']}")
            u = meta.get("usage") or {}
            rows.append({"model": model, "scenario": sc, "approach": ap, "run": meta["run"], "status": meta["status"],
                         **out["metrics"],
                         "input_tokens": u.get("input_tokens"), "output_tokens": u.get("output_tokens"),
                         "cost_usd": meta.get("cost_usd"), "latency_s": meta.get("latency_s"),
                         "generated_lines": gen_lines(d, meta),
                         "failed_tests": " ".join(r["id"] for r in out["results"] if not r["pass"])})
        browser.close()
    return rows

def gen_lines(d, meta):
    """Lines the model wrote: HTML as returned (A, C); for B1/B2 the returned JSON pretty-printed with indent 2."""
    j = os.path.join(d, "output.json")
    if os.path.exists(j):
        return len(json.dumps(json.load(open(j, encoding="utf-8")), ensure_ascii=False, indent=2).splitlines())
    h = os.path.join(d, "output.html")
    return sum(1 for line in open(h, encoding="utf-8") if line.strip()) if os.path.exists(h) and meta.get("status") != "selftest" else meta.get("generated_text_lines")

def loc(path):
    return sum(1 for line in open(path, encoding="utf-8") if line.strip())

def write_reports(rows):
    os.makedirs(RESULTS_DIR, exist_ok=True)
    if rows:
        with open(os.path.join(RESULTS_DIR, "runs.csv"), "w", newline="", encoding="utf-8-sig") as fh:
            w = csv.DictWriter(fh, fieldnames=list(rows[0].keys())); w.writeheader(); w.writerows(rows)
    cols = [("compliance", "עמידה בדרישות"), ("violation", "הפרת דרישות"), ("unrequested", "אילוצים שלא התבקשו"),
            ("structural", "תקינות מבנית"), ("semantic", "תקינות סמנטית"), ("behavioral", "תקינות התנהגותית"),
            ("library_conformity", "התאמה לספרייה")]
    def num(v, fmt):
        # round half up on the decimal value: f"{0.975:.2f}" gives 0.97, because the float is 0.97499...
        places = int(fmt.rsplit(".", 1)[1].rstrip("f"))
        d = Decimal(repr(round(v, 9))).quantize(Decimal(1).scaleb(-places), rounding=ROUND_HALF_UP)
        return format(d, fmt)
    def agg(vals, fmt=".2f"):
        vals = [v for v in vals if v is not None]
        if not vals: return "—"
        m = statistics.mean(vals)
        return f"{num(m, fmt)} ({num(min(vals), fmt)}-{num(max(vals), fmt)})"  # "-" keeps a range in order in right-to-left text if len(vals) > 1 else f"{m:{fmt}}"
    FMT = {"input_tokens": ",.0f", "output_tokens": ",.0f", "cost_usd": ".4f", "latency_s": ".1f", "generated_lines": ",.0f"}
    lines = ["# תוצאות", "", "כל ערך בטבלאות הוא ממוצע על פני ההרצות, ובסוגריים מופיע הטווח. "
             f"בזמן הבדיקה התאריך בדפדפן נקבע ל-{config.FIXED_TODAY}.", "", repro.LEGEND, ""]
    models = sorted({r["model"] for r in rows}, key=lambda m: (config.MODELS + [m]).index(m))
    for model, sc in [(m, sc) for m in models for sc in config.SCENARIOS]:
        sub = [r for r in rows if r["scenario"] == sc and r["model"] == model]
        if not sub: continue
        lines += [f"## {model}: {repro.SC_NAMES[sc]} ({sc})", "", "| גישה | n | " + " | ".join(c[1] for c in cols) + " |",
                  "|---|---|" + "---|" * len(cols)]
        for ap in config.APPROACHES:
            rs = [r for r in sub if r["approach"] == ap]
            if rs: lines.append(f"| {ap} | {len(rs)} | " + " | ".join(agg([r[c] for r in rs]) for c, _ in cols) + " |")
        lines += ["", "| גישה | טוקני קלט | טוקני פלט (כולל חשיבה) | עלות להרצה ($) | זמן (ש') | שורות שהמודל כתב |", "|---|---|---|---|---|---|"]
        for ap in config.APPROACHES:
            rs = [r for r in sub if r["approach"] == ap]
            if rs: lines.append(f"| {ap} | " + " | ".join(agg([r[c] for r in rs], FMT[c]) for c in
                                ("input_tokens", "output_tokens", "cost_usd", "latency_s", "generated_lines")) + " |")
        lines.append("")
    lines += ["## קוד שנכתב מראש (שורות לא ריקות)", "",
              f"- `ds.js`: {loc(os.path.join(ROOT, 'lib', 'ds.js'))} (משמש בגישות B1, B2 ו-C)",
              f"- `renderer.js`: {loc(os.path.join(ROOT, 'lib', 'renderer.js'))} (משמש בגישות B1 ו-B2)", "",
              f"העלות הכוללת של הניסוי: ${sum((r['cost_usd'] or 0) for r in rows):.4f}"] + \
             [f"- {m}: ${sum((r['cost_usd'] or 0) for r in rows if r['model'] == m):.4f}" for m in models]
    open(os.path.join(RESULTS_DIR, "summary.md"), "w", encoding="utf-8").write(repro.rtl("\n".join(lines)))

def write_catalog():
    os.makedirs(RESULTS_DIR, exist_ok=True)
    names = {"S": "מבנית", "A": "נגישות", "V": "סמנטית", "B": "התנהגותית", "U": "אילוץ שלא התבקש"}
    out = ["# קטלוג הבדיקות (הוגדר לפני ההרצה)", "", f"בכל הבדיקות התאריך בדפדפן נקבע ל-{config.FIXED_TODAY}.", ""]
    for sc in config.SCENARIOS:
        out += [f"## {repro.SC_NAMES[sc]} ({sc})", "", "| מזהה | קטגוריה | דרישה | תיאור | קלט | פלט צפוי | תנאי הצלחה |", "|---|---|---|---|---|---|---|"]
        for t in catalog.catalog(sc):
            cell = lambda x: str(x).replace("|", "\\|")
            out.append("| " + " | ".join(cell(x) for x in (t["id"], names[t["cat"]], t["req"], t["desc"], t["input"],
                                                              t["expected"], t["condition"])) + " |")
        out.append("")
    open(os.path.join(RESULTS_DIR, "test_catalog.md"), "w", encoding="utf-8").write(repro.rtl("\n".join(out)))

if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("--force", action="store_true"); ap.add_argument("--catalog", action="store_true")
    ap.add_argument("--runs-dir", default=RUNS_DIR); ap.add_argument("--results-dir", default=RESULTS_DIR)
    a = ap.parse_args()
    RUNS_DIR, RESULTS_DIR = os.path.abspath(a.runs_dir), os.path.abspath(a.results_dir)
    write_catalog()
    if not a.catalog:
        write_reports(evaluate_all(a.force))
        if EVAL_ENV:
            json.dump(EVAL_ENV, open(os.path.join(RESULTS_DIR, "eval_env.json"), "w", encoding="utf-8"), indent=2)
        repro.write(RUNS_DIR, RESULTS_DIR, EVAL_ENV or None)
        print("wrote results/runs.csv, results/summary.md, results/test_catalog.md, results/reproducibility.md")
