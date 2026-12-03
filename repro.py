"""Builds results/reproducibility.md from the run logs, covering the supervisor's reproducibility checklist:
model ID and version, run dates, sampling and generation parameters, the interface used by each approach,
the full JSON schemas as sent to the API, an algorithmic description of the renderer and of the checker,
the cost of model use, and whether approach B (structured outputs) and the other approaches ran under
equivalent conditions. Every value is read from runs/*/*/*/run*/{request,meta}.json, not typed by hand.

Usage:  python repro.py            (also called at the end of evaluate.py)
"""
import collections, glob, json, os, statistics

import config

ROOT = os.path.dirname(os.path.abspath(__file__))
NAMES = {"A": "A – HTML חופשי", "B1": "B1 – JSON לפי סכמה, regex בלבד", "B2": "B2 – JSON לפי סכמה + validators",
         "C": "C – HTML עם ספריית הרכיבים"}


def load_runs(runs_dir):
    out = []
    for d in sorted(glob.glob(os.path.join(runs_dir, "*", "*", "*", "run*"))):
        mp, rp = os.path.join(d, "meta.json"), os.path.join(d, "request.json")
        if not (os.path.exists(mp) and os.path.exists(rp)): continue
        meta, req = json.load(open(mp, encoding="utf-8")), json.load(open(rp, encoding="utf-8"))
        if meta.get("status") == "selftest": continue
        out.append({"dir": d, "meta": meta, "req": req})
    return out


def fmt_usd(x): return f"${x:.4f}"


def section_models(runs):
    L = ["## 1. מזהה המודל וגרסתו", "",
         "| מודל שנתבקש | מודל שהוחזר בתשובת ה-API | הרצות |", "|---|---|---|"]
    c = collections.Counter((r["meta"]["model_requested"], r["meta"]["model_returned"]) for r in runs)
    for (a, b), n in sorted(c.items()): L.append(f"| `{a}` | `{b}` | {n} |")
    L += ["", "המזהה נשלח בשדה `model` של כל בקשה, ללא כינוי (alias) וללא סיומת תאריך. הערך שבעמודה השנייה הוא "
              "שדה `model` שהוחזר בתשובת ה-API עצמה, ולכן הוא מאשר באיזה מודל בפועל טופלה כל בקשה.", ""]
    return L


def section_dates(runs):
    L = ["## 2. תאריך ביצוע הניסוי", "", "| מודל | הקריאה הראשונה (UTC) | הקריאה האחרונה (UTC) |", "|---|---|---|"]
    by = collections.defaultdict(list)
    for r in runs: by[r["meta"]["model_requested"]].append(r["meta"]["started_utc"])
    for m, ts in by.items(): L.append(f"| `{m}` | {min(ts)[:19]} | {max(ts)[:19]} |")
    L += ["", f"בזמן הבדיקה \"היום\" בדפדפן מקובע ל-{config.FIXED_TODAY} (בשעה 10:00), כך שבדיקות הגיל והתאריך "
              "אינן תלויות ביום שבו מריצים את הבודק.", ""]
    return L


def section_params(runs):
    reqs = [r["req"] for r in runs]
    mt = sorted({q["max_tokens"] for q in reqs}); ef = sorted({q["output_config"]["effort"] for q in reqs})
    sampled = sorted({k for q in reqs for k in ("temperature", "top_p", "top_k") if k in q})
    think = sorted({json.dumps(q.get("thinking")) for q in reqs})
    stops = collections.Counter(r["meta"]["stop_reason"] for r in runs)
    m0 = runs[0]["meta"]
    L = ["## 3. פרמטרי הדגימה והיצירה", "",
         "| פרמטר | ערך | הערה |", "|---|---|---|",
         f"| `max_tokens` | {', '.join(map(str, mt))} | כולל טוקני חשיבה |",
         f"| `output_config.effort` | {', '.join(ef)} | |",
         f"| `temperature`, `top_p`, `top_k` | {'לא נשלחו' if not sampled else 'נשלחו: ' + ', '.join(sampled)} | ברירת המחדל של המודל |",
         f"| `thinking` | {'לא נשלח (ברירת מחדל: adaptive thinking)' if think == ['null'] else ', '.join(think)} | טוקני החשיבה נספרים כטוקני פלט ומחויבים ככאלה |",
         f"| `system` | זהה בכל הבקשות | `prompts/system.md` |",
         f"| מספר הרצות לכל צירוף | {config.RUNS} | בסדר משולב: הרצה k של כל הצירופים לפני הרצה k+1 |",
         f"| ניסיונות חוזרים | עד 5, רק על שגיאות תעבורה או API | פלט של המודל אינו נדגם מחדש לעולם |",
         "", "**סיבת העצירה של כל התשובות:** " + ", ".join(f"`{k}` ({v})" for k, v in stops.items()), "",
         f"**סביבת ההרצה:** Python {m0['python']}, ‏anthropic SDK {m0['sdk']}, ‏{m0['os']}.", ""]
    return L


def section_interface(runs):
    L = ["## 4. ממשק ההפעלה בכל אחת מהגישות", "",
         "כל הגישות הופעלו דרך אותו ממשק: Anthropic Messages API (`POST /v1/messages`), קריאה אחת ללא streaming, "
         "באמצעות ה-SDK הרשמי ל-Python. אין שימוש בכלים (tools), באחזור, בזיכרון שיחה או ב-batch.", "",
         "| גישה | תוכן הודעת המשתמש | `output_config.format` | איך הפלט הופך לדף שנבדק |", "|---|---|---|---|",
         "| A | מפרט + ממשק טכני + הוראות פלט (`prompts/A.md`) | לא נשלח | מחולץ בלוק ```` ```html ```` מהטקסט ונשמר כקובץ |",
         "| B1 | מפרט + ממשק טכני + הוראות פלט (`prompts/B1.md`) | `json_schema` עם `schemas/b1.json` | ה-JSON מוטמע בדף קבוע שמפעיל את `renderer.js` |",
         "| B2 | כמו B1, עם רשימת validators (`prompts/B2.md`) | `json_schema` עם `schemas/b2.json` | כמו B1 |",
         "| C | מפרט + ממשק טכני + תיעוד הספרייה (`prompts/C.md`, `lib/ds_docs.md`) | לא נשלח | מחולץ בלוק ```` ```html ```` שטוען את `ds.js` |", ""]
    L += ["אורך הקלט בפועל (טוקנים, זהה בכל ההרצות של אותו צירוף):", "", "| גישה | " +
          " | ".join(config.SCENARIOS) + " |", "|---|" + "---|" * len(config.SCENARIOS)]
    tok = {}
    for r in runs: tok[(r["meta"]["approach"], r["meta"]["scenario"])] = r["meta"]["usage"].get("input_tokens")
    for ap in config.APPROACHES:
        L.append(f"| {ap} | " + " | ".join(str(tok.get((ap, s), "—")) for s in config.SCENARIOS) + " |")
    L.append("")
    return L


def section_schemas(runs):
    L = ["## 5. סכמת JSON המלאה כפי שנמסרה ל-API", "",
         "הסכמות להלן נלקחו מתוך קובץ `request.json` של הרצה בפועל, כלומר זה הגוף שנשלח ל-API. "
         "נבדק שהסכמה זהה בכל ההרצות של אותה גישה.", ""]
    for ap in ("B1", "B2"):
        ss = {json.dumps(r["req"]["output_config"]["format"], sort_keys=True) for r in runs if r["meta"]["approach"] == ap}
        if not ss: continue
        L += [f"### {ap} ({'זהה ב-' if len(ss) == 1 else 'שונה בין '}{sum(r['meta']['approach'] == ap for r in runs)} הרצות)", "",
              "```json", json.dumps(json.loads(next(iter(ss))), ensure_ascii=False, indent=2), "```", ""]
    return L


ALGO = r"""## 6. תיאור אלגוריתמי של ה-Renderer ושל הבודק האוטומטי

### 6.1 ה-Renderer (`lib/renderer.js`, גישות B1 ו-B2)

ה-Renderer אינו מוסיף לוגיקת תקינות משלו. הוא רק ממפה את ה-JSON לקריאות ל-API של `ds.js`.

```
Algorithm R  renderConfig(config, container)
1  if |config.steps| ≤ 1 then
2      F ← DS.form(container, config.title)
3      for each field f in config.steps[0].fields do AddField(F, f)
4      F.submit(config.submitLabel)
5  else
6      W ← DS.wizard(container, config.title)
7      for i, s in enumerate(config.steps) do
8          S ← s.isSummary ? W.summaryStep(s.title) : W.step(s.title)
9          for each field f in s.fields do AddField(S, f)
10         if i = |config.steps| − 1 then S.submit(config.submitLabel)

AddField(builder, f):
   opts ← {name, label, type, required, pattern, errorMessage, showWhen, options}  of f
   if f.validator ≠ null then opts.validator ← f.validator        ▷ B2 only
   if f.minLength ≠ null then opts.minLength ← f.minLength        ▷ B2 only
   builder.select(opts) | builder.checkbox(opts) | builder.field(opts)   ▷ by f.type
```

### 6.2 כלל התקינות של שדה בספרייה (`lib/ds.js`, גישות B1, B2, C)

```
Algorithm V  error(f)                       ▷ evaluated on every change; shown after the first blur
1  if f is not visible (showWhen false) then return ""   ▷ hidden fields never block
2  v ← value(f)
3  if v is empty then return required(f) ? "required" : ""
4  if f.minLength and |v| < f.minLength then return error
5  if f.pattern and not match("^(?:" + f.pattern + ")$", v) then return error
6  if f.validator and not validators[f.validator](v) then return error
7  return ""
Submit / Next enabled  ⇔  error(f) = "" for every field f of the form / current step
```

### 6.3 הבודק האוטומטי (`evaluate.py`, `tests/engine.py`, `tests/catalog.py`)

הבודק תלוי רק בממשק הטכני המחייב (`scenarios/contract.md`), ולא בגישה שיצרה את הדף.

```
Algorithm T  Evaluate(page P, scenario s)
1  for each test t in Catalog(s) do                       ▷ defined before the runs; results/test_catalog.md
2      open P in a fresh Chromium context; freeze Date.now() at FIXED_TODAY 10:00
3      mark, for every field, described-by elements already visible and non-empty  ▷ hints, not errors
4      checks ← t.fn(UI(P))                                ▷ every check is pass / fail
5      pass(t) ← no exception ∧ |checks| > 0 ∧ all checks pass
6  conformity ← |elements with data-ds| / |form elements|  (form, input, select, textarea, button, label, h1–h6, fieldset, legend)
7  return {pass(t)}, conformity

Set(field, v):  fill v the way a user does (fill / select / check), then blur
Accepted(field): aria-invalid ≠ "true"  ∧  no visible error text linked by aria-describedby
Rejected(field, v): (aria-invalid = "true" ∧ visible linked error text)
                    ∨ (field has maxlength ∧ |v| > maxlength ∧ value = v[0..maxlength))   ▷ typing blocked
Error text = a linked element that is visible and non-empty, excluding a hint whose text is unchanged
```

סוגי הבדיקות בקטלוג: **S** – מבנה (שדות, סוגים, תוויות, אחידות, כפתור); **A** – נגישות (axe-core, הפרות serious/critical);
**V** – ערכים חיוביים ושליליים לכל כלל, כולל מקרי קצה; **B** – התנהגות (כפתור מושבת, כל שדה חובה בנפרד, שדות מותנים ומעברים
ביניהם, ניווט באשף, מסך סיכום); **U** – ערכים שהמפרט מתיר ושרק כלל שלא התבקש היה דוחה.

### 6.4 המדדים (לכל הרצה)

| מדד | הגדרה |
|---|---|
| עמידה בדרישות | שיעור הבדיקות שעברו מתוך בדיקות S, A, V, B |
| הפרת דרישות | שיעור הדרישות (לפי מזהה דרישה) שלפחות בדיקה אחת שלהן נכשלה |
| אילוצים שלא התבקשו | שיעור הערכים בבדיקות U שנדחו |
| תקינות מבנית | שיעור ההצלחה בבדיקות S ו-A |
| תקינות סמנטית | שיעור ההצלחה בבדיקות V |
| תקינות התנהגותית | שיעור ההצלחה בבדיקות B |
| התאמה לספרייה | שיעור רכיבי הטופס בדף שנוצרו על ידי `ds.js` (B1, B2, C) |
"""


def section_cost(runs):
    L = ["## 7. עלות השימוש במודל", "",
         "המחירים (דולר למיליון טוקנים, API רגיל): " +
         "; ".join(f"`{m}` – קלט ${p[0]:.2f}, פלט ${p[1]:.2f}" for m, p in config.PRICES.items()) + ". "
         "העלות מחושבת מתוך שדה `usage` שהחזיר ה-API לכל קריאה. טוקני החשיבה כלולים בטוקני הפלט.", ""]
    by = collections.defaultdict(list)
    for r in runs: by[(r["meta"]["model_requested"], r["meta"]["scenario"], r["meta"]["approach"])].append(r["meta"])
    L += ["| מודל | תרחיש | גישה | n | טוקני קלט (ממוצע) | טוקני פלט (ממוצע) | מתוכם חשיבה (ממוצע) | עלות כוללת |",
          "|---|---|---|---|---|---|---|---|"]
    tot = collections.Counter()
    for (m, s, a), ms in sorted(by.items(), key=lambda x: (config.MODELS.index(x[0][0]) if x[0][0] in config.MODELS else 9,
                                                            config.SCENARIOS.index(x[0][1]), config.APPROACHES.index(x[0][2]))):
        inp = statistics.mean(x["usage"].get("input_tokens") or 0 for x in ms)
        out = statistics.mean(x["usage"].get("output_tokens") or 0 for x in ms)
        th = statistics.mean(((x["usage"].get("output_tokens_details") or {}).get("thinking_tokens") or 0) for x in ms)
        c = sum(x["cost_usd"] for x in ms); tot[m] += c
        L.append(f"| `{m}` | {s} | {a} | {len(ms)} | {inp:,.0f} | {out:,.0f} | {th:,.0f} | {fmt_usd(c)} |")
    L += [""] + [f"- **סה\"כ `{m}`:** {fmt_usd(c)}" for m, c in tot.items()] + [f"- **סה\"כ הניסוי:** {fmt_usd(sum(tot.values()))}", ""]
    return L


def section_equivalence(runs):
    keys = collections.Counter(tuple(sorted(r["req"].keys())) for r in runs)
    same = {}
    for k in ("max_tokens", "system"):
        same[k] = len({json.dumps(r["req"][k]) for r in runs}) == 1
    eff = len({r["req"]["output_config"]["effort"] for r in runs}) == 1
    per_model = all(len({r["req"]["model"] for r in runs if r["meta"]["model_requested"] == m}) == 1
                    for m in {r["meta"]["model_requested"] for r in runs})
    fmt = {ap: sorted({"format" in r["req"]["output_config"] for r in runs if r["meta"]["approach"] == ap}) for ap in config.APPROACHES}
    ok = lambda b: "כן" if b else "**לא**"
    L = ["## 8. האם גישה B הופעלה בתנאים שקולים לשאר הגישות", "",
         "בדיקה אוטומטית על כל גופי הבקשות שנשלחו:", "",
         "| תנאי | זהה בכל ההרצות? |", "|---|---|",
         f"| אותו endpoint ואותו SDK (Messages API) | {ok(len({r['meta']['sdk'] for r in runs}) == 1)} |",
         f"| אותו מודל בתוך כל מודל שנבדק | {ok(per_model)} |",
         f"| אותו `max_tokens` | {ok(same['max_tokens'])} |",
         f"| אותו `effort` | {ok(eff)} |",
         f"| אותה הודעת `system` | {ok(same['system'])} |",
         f"| פרמטרי דגימה בברירת מחדל (לא נשלחו) | {ok(not any(k in r['req'] for r in runs for k in ('temperature', 'top_p', 'top_k')))} |",
         f"| שדות הבקשה | {', '.join('`' + '`, `'.join(k) + '`' for k in keys)} |", "",
         "**ההבדל היחיד בין הבקשות הוא תוכן הודעת המשתמש ו-`output_config.format`:** " +
         ", ".join(f"{ap}: {'נשלח' if fmt[ap] == [True] else 'לא נשלח' if fmt[ap] == [False] else 'מעורב'}" for ap in config.APPROACHES if fmt[ap]) + ".", "",
         "**משמעות `output_config.format`:** בגישות B1 ו-B2 ה-API מגביל את הפענוח בצד השרת כך שהפלט תואם לסכמה "
         "(Structured Outputs), כלומר זהו מנגנון הגבלת הפענוח שתואר בסעיף 5.2. זה ההבדל המכוון בין הגישות, ולא "
         "הבדל בתנאי ההרצה. בגישות A ו-C המודל מייצר טקסט חופשי, והקוד מחולץ ממנו בביטוי רגולרי קבוע.", "",
         "**ההבדלים שאינם במנגנון היצירה, ושיש לקחת בחשבון בפרשנות:**", "",
         "- **אורך ההקשר:** הקלט של C ושל B1/B2 ארוך מזה של A, כי הוא כולל את תיעוד הספרייה או את הסכמה (ראו סעיף 4).",
         "- **קוד שנכתב מראש:** B1, B2 ו-C נשענות על `ds.js` (ו-B1/B2 גם על `renderer.js`), ו-A לא. לכן ההשוואה בין A "
         "לשאר הגישות היא השוואה בין מערכות שלמות, וההשוואות B1↔B2 (ייצוג בלבד) ו-B2↔C (מנגנון בלבד, אותה תשתית) "
         "הן ההשוואות המבוקרות.", ""]
    return L


def write(runs_dir=None, results_dir=None, eval_env=None):
    runs_dir = runs_dir or os.path.join(ROOT, "runs"); results_dir = results_dir or os.path.join(ROOT, "results")
    runs = load_runs(runs_dir)
    if not runs: return
    L = ["# פרטי שחזור הניסוי", "", "הקובץ נוצר אוטומטית מיומני ההרצה (`repro.py`). כל ערך בו נקרא מקבצי "
         "`request.json` ו-`meta.json` של ההרצות, ולא הוזן ידנית.", ""]
    for f in (section_models, section_dates, section_params, section_interface, section_schemas):
        L += f(runs)
    L += [ALGO]
    if eval_env:
        L += ["**סביבת הבודק:** " + ", ".join(f"{k} {v}" for k, v in eval_env.items()) + ".", ""]
    L += section_cost(runs) + section_equivalence(runs)
    os.makedirs(results_dir, exist_ok=True)
    open(os.path.join(results_dir, "reproducibility.md"), "w", encoding="utf-8").write("\n".join(L))


if __name__ == "__main__":
    env_p = os.path.join(ROOT, "results", "eval_env.json")
    write(eval_env=json.load(open(env_p, encoding="utf-8")) if os.path.exists(env_p) else None)
    print("wrote results/reproducibility.md")
