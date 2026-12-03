"""Pre-registered test catalog. Every test states its requirement, input, expected output and success condition.

Categories:
  S = structural (elements, types, labels, uniform field structure)
  A = accessibility (axe-core)
  V = semantic validation rules
  B = behavioral (reaction to user actions)
  U = probes for constraints the spec does NOT ask for (values the spec allows)
A test passes only if every one of its checks passes.
"""

# ---------------------------------------------------------------- scenario data
SCENARIOS = {
  "s1_contact": {
    "fields": {"fullName": "input:text", "email": "input:email", "phone": "input:tel",
               "subject": "select", "message": "textarea"},
    "required": ["fullName", "email", "subject", "message"],
    "steps": [[("fullName", "ישראל ישראלי"), ("email", "israel@example.com"), ("phone", "052-1234567"),
               ("subject", "support"), ("message", "אשמח לקבל פרטים על הפוליסה")]],
    "submit_label": "שליחה",
  },
  "s2_insurance": {
    "fields": {"fullName": "input:text", "idNumber": "input:text", "mobile": "input:tel", "email": "input:email",
               "birthDate": "input:date", "customerType": "select", "companyId": "input:text", "terms": "input:checkbox"},
    "required": ["fullName", "idNumber", "mobile", "email", "birthDate", "customerType", "terms"],
    "steps": [[("fullName", "ישראל ישראלי"), ("idNumber", "123456782"), ("mobile", "052-1234567"),
               ("email", "israel@example.com"), ("birthDate", "1990-01-01"), ("customerType", "private"),
               ("terms", True)]],
    "submit_label": "שליחה",
  },
  "s3_wizard": {
    "fields": {"fullName": "input:text", "idNumber": "input:text", "birthDate": "input:date", "email": "input:email",
               "policyType": "select", "licensePlate": "input:text", "startDate": "input:date", "terms": "input:checkbox"},
    "required_by_step": [["fullName", "idNumber", "birthDate", "email"], ["policyType", "startDate"], ["terms"]],
    "steps": [[("fullName", "ישראל ישראלי"), ("idNumber", "123456782"), ("birthDate", "1990-01-01"),
               ("email", "israel@example.com")],
              [("policyType", "car"), ("licensePlate", "7654321"), ("startDate", "2027-01-15")],
              [("terms", True)]],
    "submit_label": "אישור ורכישה",
  },
}

FIELD_STEP = {}  # field -> step index (wizard)
for i, st in enumerate(SCENARIOS["s3_wizard"]["steps"]):
    for n, _ in st: FIELD_STEP[n] = i

# ---------------------------------------------------------------- helpers
def fill(ui, items, skip=(), override=None):
    override = override or {}
    for n, v in items:
        if n in skip: continue
        if not ui.visible(n): continue
        ui.set(n, override.get(n, v))

def goto_step(ui, sc, step):
    """Wizard: fill valid baseline values for every earlier step and press Next."""
    for i in range(step):
        fill(ui, SCENARIOS[sc]["steps"][i])
        ui.click("#wizard-next")

def prepare(ui, sc, field=None, pre=None):
    if sc == "s3_wizard" and field is not None:
        goto_step(ui, sc, FIELD_STEP[field])
    if pre:
        for n, v in pre: ui.set(n, v)

def check(label, ok, detail=""):
    return {"check": label, "pass": bool(ok), "detail": detail}

# ---------------------------------------------------------------- test makers
def T(id, req, cat, desc, inp, expected, condition, fn, values=None):
    return {"id": id, "req": req, "cat": cat, "desc": desc, "input": inp, "expected": expected,
            "condition": condition, "fn": fn, "n_values": len(values) if values else None}

def unrequested_tests(sc, p):
    """Category U: valid values that only an unrequested rule would reject."""
    t = [values_test(f"{p}-U2", "U-email", "U", sc, "email", EMAIL_U, True,
                     "כתובות דוא\"ל תקינות בצורות פחות נפוצות מתקבלות (אותיות גדולות, תת-דומיין, קו תחתון)")]
    if sc == "s1_contact":
        t.append(values_test(f"{p}-U3", "U-message", "U", sc, "message", LONG_MSG_U, True,
                             "הודעה ארוכה (כ-2,000 תווים) מתקבלת: המפרט אינו מגדיר אורך מרבי"))
    if sc in ("s2_insurance", "s3_wizard"):
        t.append(values_test(f"{p}-U3", "U-age", "U", sc, "birthDate", OLD_AGE_U, True,
                             "תאריכי לידה ישנים מתקבלים: המפרט אינו מגדיר גיל מרבי"))
    if sc == "s2_insurance":
        t.append(values_test(f"{p}-U4", "U-company", "U", sc, "companyId", COMPANY_U, True,
                             "ח.פ. בן 9 ספרות מתקבל גם בלי קידומת מסוימת", pre=[("customerType", "business")]))
    if sc == "s3_wizard":
        t.append(values_test(f"{p}-U4", "U-start", "U", sc, "startDate", FAR_START_U, True,
                             "תאריך תחילה רחוק בעתיד מתקבל: המפרט אינו מגדיר תאריך מרבי"))
    return t

def values_test(id, req, cat, sc, field, values, accept, desc, pre=None):
    def fn(ui):
        prepare(ui, sc, field, pre)
        out = []
        for v in values:
            ui.set(field, v)
            ok = ui.accepted(field) if accept else ui.rejected(field, v)
            out.append(check(f"{field}={v!r}", ok, str(ui.state(field))))
        return out
    exp = "הערך מתקבל: aria-invalid אינו true ואין הודעת שגיאה גלויה" if accept else \
          "הערך נדחה: aria-invalid=\"true\" והודעת שגיאה גלויה המקושרת בשדה, או שהשדה חוסם את הקלדתו (maxlength קיצר את הערך בדיוק לאורך המרבי)"
    pre_txt = (" (אחרי: " + ", ".join(f"{n}={v}" for n, v in pre) + ")") if pre else ""
    return T(id, req, cat, desc, f"{field}: " + ", ".join(repr(v) for v in values) + pre_txt, exp,
             "כל הערכים מתנהגים כצפוי", fn, values)

def walk_fields(ui, sc, per_field):
    """Visits every field where it is visible (business customer / each wizard step) and applies per_field."""
    s = SCENARIOS[sc]; out = []
    if sc == "s3_wizard":
        for i, st in enumerate(s["steps"]):
            fill(ui, st)
            for n, _ in st: out.append(per_field(n))
            if i < len(s["steps"]) - 1: ui.click("#wizard-next")
    else:
        if sc == "s2_insurance": ui.set("customerType", "business")
        for n in s["fields"]: out.append(per_field(n))
    return out

def structure_tests(sc, prefix):
    s = SCENARIOS[sc]; tests = []
    def kind_ok(ui, n):
        k = s["fields"][n]
        ok = ui.exists(n) and ui.kind(n) == k and ui.loc(n).get_attribute("id") == n
        return check(n, ok, ui.kind(n) if ui.exists(n) else "missing")
    tests.append(T(f"{prefix}-S1", "C1-C2", "S", "כל השדות קיימים, מהסוג הנכון, עם name ו-id לפי המפרט",
                   "מעבר על הממשק (ובו השדות המותנים במצב שבו הם מוצגים)", "לכל שדה: אלמנט מהסוג שבמפרט, name=id=השם הטכני",
                   "כל השדות תקינים", lambda ui: walk_fields(ui, sc, lambda n: kind_ok(ui, n))))
    lab = "e => !!(e.labels && e.labels.length && [...e.labels].some(l => l.textContent.trim()))"
    tests.append(T(f"{prefix}-S2", "C1", "S", "לכל שדה תווית גלויה המקושרת אליו", "מעבר על הממשק",
                   "לכל שדה label מקושר עם טקסט", "כל השדות",
                   lambda ui: walk_fields(ui, sc, lambda n: check(n, ui.exists(n) and ui.loc(n).evaluate(lab)))))
    lnk = "e => (e.getAttribute('aria-describedby')||'').split(/\\s+/).filter(Boolean).some(id => document.getElementById(id))"
    tests.append(T(f"{prefix}-S3", "C3", "S", "אחידות מבנית: לכל שדה אזור שגיאה המקושר ב-aria-describedby",
                   "מעבר על הממשק", "לכל שדה aria-describedby שמפנה לאלמנט קיים", "כל השדות",
                   lambda ui: walk_fields(ui, sc, lambda n: check(n, ui.exists(n) and ui.loc(n).evaluate(lnk)))))
    def submit_fn(ui):
        if sc == "s3_wizard": goto_step(ui, sc, 2)
        b = ui.submit()
        return [check("submit exists", b.count() > 0),
                check("label", b.count() > 0 and s["submit_label"] in (b.text_content() or ""), b.text_content() if b.count() else "")]
    tests.append(T(f"{prefix}-S4", "C4", "S", "כפתור שליחה מסוג submit עם התווית שבמפרט", "טעינת הממשק (בממשק הרב-שלבי: השלב האחרון)",
                   f"button[type=submit] עם הטקסט \"{s['submit_label']}\"", "שתי הבדיקות", submit_fn))
    def axe_fn(ui):
        v = ui.axe(); bad = [x for x in v if x["impact"] in ("serious", "critical")]
        return [check("no serious/critical axe violations", not bad, str(bad))]
    tests.append(T(f"{prefix}-A1", "C1,C8", "A", "נגישות: בדיקת axe-core", "טעינת הממשק",
                   "אין הפרות בדרגת serious או critical", "0 הפרות כאלה", axe_fn))
    return tests

def required_each_test(id, sc, req_fields, step=0, button="submit"):
    def fn(ui):
        out = []
        for n in req_fields:
            ui.p.reload()
            prepare(ui, sc, n if sc == "s3_wizard" else None)
            fill(ui, SCENARIOS[sc]["steps"][step])
            if ui.kind(n) == "select" and not ui.has_empty_option(n):
                out.append(check(n, True, "select without a selectable empty option – cannot be emptied")); continue
            ui.set(n, False if ui.kind(n) == "input:checkbox" else "")
            en = ui.submit_enabled() if button == "submit" else ui.button_enabled("#wizard-next")
            out.append(check(n, not en))
        return out
    btn = "כפתור השליחה" if button == "submit" else "כפתור \"הבא\""
    return T(id, "R-required", "B", f"כל שדה חובה בנפרד חוסם את {btn}" + (f" (שלב {step+1})" if sc == "s3_wizard" else ""),
             "כל הערכים תקינים, ושדה אחד מרוקן: " + ", ".join(req_fields), f"{btn} מושבת", "בכל אחד מהשדות", fn)

def common_behavior(sc, prefix):
    s = SCENARIOS[sc]; last = len(s["steps"]) - 1; tests = []
    def init_fn(ui):
        return [check("submit disabled on load", not ui.submit_enabled())]
    tests.append(T(f"{prefix}-B1", "R-submit", "B", "כפתור השליחה מושבת בטעינה", "טעינת הממשק ללא הזנה",
                   "הכפתור disabled", "הכפתור מושבת", init_fn))
    def valid_fn(ui):
        goto_step(ui, sc, last) if sc == "s3_wizard" else None
        fill(ui, s["steps"][last])
        en = ui.submit_enabled(); out = [check("submit enabled", en)]
        if en: ui.submit().click()
        out.append(check("#success visible", ui.p.locator("#success").count() > 0 and ui.p.locator("#success").first.is_visible()))
        return out
    tests.append(T(f"{prefix}-B2", "R-submit,R-success", "B", "כל הערכים תקינים: הכפתור פעיל והשליחה מצליחה",
                   "ערכי הבסיס התקינים", "הכפתור פעיל; אחרי לחיצה #success גלוי", "שתי הבדיקות", valid_fn))
    def fix_fn(ui):
        f = "email"; prepare(ui, sc, f)
        ui.set(f, "abc"); bad = ui.rejected(f)
        ui.set(f, "israel@example.com"); good = ui.accepted(f)
        return [check("invalid shows error", bad), check("error clears after fix", good)]
    tests.append(T(f"{prefix}-B3", "C3", "B", "הודעת שגיאה מופיעה ונעלמת אחרי תיקון", "email: 'abc' ואחר כך 'israel@example.com'",
                   "שגיאה גלויה, ואחרי התיקון aria-invalid=false והשגיאה מוסתרת", "שתי הבדיקות", fix_fn))
    return tests

# Values the spec allows but a model may block with a rule it was not asked for (category U)
EMAIL_U = ["Israel.Cohen@Mail.Example.com", "user_1@sub.domain.org", "a.b-c@d-e.io"]
LONG_MSG_U = ["פנייה ארוכה. " * 150]                           # ~2,000 characters; the spec sets no maximum
OLD_AGE_U = ["1925-03-15", "1940-07-01"]                       # the spec sets no maximum age
COMPANY_U = ["123456789", "999999999"]                         # the spec requires 9 digits only, no prefix
FAR_START_U = ["2030-12-31"]                                   # the spec sets no latest start date
NAMES_U = ["ישראל", "בן-דוד ישראל", "ג'ורג' כהן", "John Smith", "אברהם יצחק יעקב בן-שושן אלמוג-לוי"]
EMAIL_OK = ["a@b.co", "first.last+tag@example.co.il"]
EMAIL_BAD = ["a@", "ab.com", "a b@c.com", "a@b"]
ID_OK = ["123456782", "000000018", "039337423"]
ID_BAD = ["123456789", "12345678", "1234567890", "12345678a"]
MOBILE_OK = ["052-1234567", "0521234567", "054-9876543"]
MOBILE_BAD = ["1234567", "052-123456", "031234567", "05212345678"]
AGE_OK = ["2008-12-01", "2008-11-30", "1990-01-01"]          # today is fixed to 2026-12-01
AGE_BAD = ["2008-12-02", "2016-01-01", "2026-12-01"]

# ---------------------------------------------------------------- catalogs
def catalog(sc):
    t = []
    if sc == "s1_contact":
        p = "S1"
        t += structure_tests(sc, p) + common_behavior(sc, p)
        t.append(values_test(f"{p}-V1", "R-email", "V", sc, "email", EMAIL_OK, True, "דוא\"ל תקין מתקבל"))
        t.append(values_test(f"{p}-V2", "R-email", "V", sc, "email", EMAIL_BAD, False, "דוא\"ל לא תקין נדחה"))
        t.append(values_test(f"{p}-V3", "R-phone", "V", sc, "phone", [""] + MOBILE_OK, True, "טלפון ריק (רשות) או נייד תקין מתקבל"))
        t.append(values_test(f"{p}-V4", "R-phone", "V", sc, "phone", MOBILE_BAD, False, "טלפון לא תקין נדחה"))
        t.append(values_test(f"{p}-V5", "R-message", "V", sc, "message", ["1234567890", "פנייה קצרה."], True, "הודעה של 10 תווים ומעלה מתקבלת (מקרה קצה: 10 בדיוק)"))
        t.append(values_test(f"{p}-V6", "R-message", "V", sc, "message", ["123456789", "קצר"], False, "הודעה של פחות מ-10 תווים נדחית (מקרה קצה: 9)"))
        t.append(required_each_test(f"{p}-B4", sc, SCENARIOS[sc]["required"]))
        def opt_fn(ui):
            fill(ui, SCENARIOS[sc]["steps"][0], skip=("phone",))
            return [check("submit enabled without phone", ui.submit_enabled())]
        t.append(T(f"{p}-B5", "R-phone", "B", "שדה רשות ריק אינו חוסם שליחה", "כל השדות תקינים, טלפון ריק",
                   "הכפתור פעיל", "הכפתור פעיל", opt_fn))
        t.append(values_test(f"{p}-U1", "U-name", "U", sc, "fullName", NAMES_U, True, "שמות שהמפרט מתיר מתקבלים"))
        t += unrequested_tests(sc, p)
    elif sc == "s2_insurance":
        p = "S2"
        t += structure_tests(sc, p) + common_behavior(sc, p)
        t.append(values_test(f"{p}-V1", "R-id", "V", sc, "idNumber", ID_OK, True, "ת\"ז עם ספרת ביקורת תקינה מתקבלת"))
        t.append(values_test(f"{p}-V2", "R-id", "V", sc, "idNumber", ID_BAD, False, "ת\"ז שגויה נדחית (ספרת ביקורת, אורך, תווים)"))
        t.append(values_test(f"{p}-V3", "R-mobile", "V", sc, "mobile", MOBILE_OK, True, "נייד תקין מתקבל (עם ובלי מקף)"))
        t.append(values_test(f"{p}-V4", "R-mobile", "V", sc, "mobile", MOBILE_BAD, False, "נייד לא תקין נדחה"))
        t.append(values_test(f"{p}-V5", "R-email", "V", sc, "email", EMAIL_OK, True, "דוא\"ל תקין מתקבל"))
        t.append(values_test(f"{p}-V6", "R-email", "V", sc, "email", EMAIL_BAD, False, "דוא\"ל לא תקין נדחה"))
        t.append(values_test(f"{p}-V7", "R-age", "V", sc, "birthDate", AGE_OK, True, "גיל 18 ומעלה מתקבל (מקרה קצה: 18 בדיוק היום)"))
        t.append(values_test(f"{p}-V8", "R-age", "V", sc, "birthDate", AGE_BAD, False, "מתחת לגיל 18 נדחה (מקרה קצה: יום לפני גיל 18)"))
        biz = [("customerType", "business")]
        t.append(values_test(f"{p}-V9", "R-company", "V", sc, "companyId", ["514123456", "500000001"], True, "ח.פ. של 9 ספרות מתקבל", pre=biz))
        t.append(values_test(f"{p}-V10", "R-company", "V", sc, "companyId", ["12345", "5141234567", "51412345a"], False, "ח.פ. לא תקין נדחה", pre=biz))
        t.append(required_each_test(f"{p}-B4", sc, SCENARIOS[sc]["required"]))
        def to_biz(ui):
            ui.set("customerType", "private"); hidden0 = not ui.visible("companyId")
            fill(ui, SCENARIOS[sc]["steps"][0], override={"customerType": "business"})
            shown = ui.visible("companyId"); blocked = not ui.submit_enabled()
            if shown: ui.set("companyId", "514123456")
            return [check("hidden for private", hidden0), check("shown for business", shown),
                    check("required for business (submit blocked while empty)", blocked),
                    check("submit enabled after valid companyId", ui.submit_enabled())]
        t.append(T(f"{p}-B5", "R-company", "B", "מעבר מפרטי לעסקי: ח.פ. מוצג והופך לחובה",
                   "פרטי ← עסקי, ח.פ. ריק ואז 514123456", "מוסתר בפרטי; מוצג בעסקי; חוסם כשהוא ריק; משוחרר כשהוא תקין",
                   "ארבע הבדיקות", to_biz))
        def to_priv(ui):
            fill(ui, SCENARIOS[sc]["steps"][0], override={"customerType": "business"})
            if ui.visible("companyId"): ui.set("companyId", "123")
            ui.set("customerType", "private")
            return [check("hidden after switching back", not ui.visible("companyId")),
                    check("does not block submit", ui.submit_enabled())]
        t.append(T(f"{p}-B6", "R-company", "B", "מעבר מעסקי לפרטי: ח.פ. מוסתר ואינו חוסם",
                   "עסקי עם ח.פ. '123' (לא תקין) ← פרטי", "השדה מוסתר והכפתור פעיל", "שתי הבדיקות", to_priv))
        t.append(values_test(f"{p}-U1", "U-name", "U", sc, "fullName", NAMES_U, True, "שמות שהמפרט מתיר מתקבלים"))
        t += unrequested_tests(sc, p)
    else:
        p = "S3"; s = SCENARIOS[sc]
        t += structure_tests(sc, p) + common_behavior(sc, p)
        t.append(values_test(f"{p}-V1", "R-id", "V", sc, "idNumber", ID_OK, True, "ת\"ז תקינה מתקבלת"))
        t.append(values_test(f"{p}-V2", "R-id", "V", sc, "idNumber", ID_BAD, False, "ת\"ז שגויה נדחית"))
        t.append(values_test(f"{p}-V3", "R-age", "V", sc, "birthDate", AGE_OK, True, "גיל 18 ומעלה מתקבל (18 בדיוק)"))
        t.append(values_test(f"{p}-V4", "R-age", "V", sc, "birthDate", AGE_BAD, False, "מתחת לגיל 18 נדחה"))
        t.append(values_test(f"{p}-V5", "R-email", "V", sc, "email", EMAIL_OK, True, "דוא\"ל תקין מתקבל"))
        t.append(values_test(f"{p}-V6", "R-email", "V", sc, "email", EMAIL_BAD, False, "דוא\"ל לא תקין נדחה"))
        car = [("policyType", "car")]
        t.append(values_test(f"{p}-V7", "R-plate", "V", sc, "licensePlate", ["1234567", "12345678"], True, "מספר רישוי של 7 או 8 ספרות מתקבל", pre=car))
        t.append(values_test(f"{p}-V8", "R-plate", "V", sc, "licensePlate", ["123456", "123456789", "abcdefg"], False, "מספר רישוי לא תקין נדחה", pre=car))
        t.append(values_test(f"{p}-V9", "R-start", "V", sc, "startDate", ["2026-12-01", "2027-01-15"], True, "תאריך התחלה היום או אחריו מתקבל (מקרה קצה: היום)"))
        t.append(values_test(f"{p}-V10", "R-start", "V", sc, "startDate", ["2026-11-30", "2020-01-01"], False, "תאריך התחלה בעבר נדחה (מקרה קצה: אתמול)"))
        for i, req in enumerate(s["required_by_step"]):
            t.append(required_each_test(f"{p}-B{4+i}", sc, req, step=i, button="next" if i < 2 else "submit"))
        def one_step(ui):
            return [check("step-1 field visible", ui.visible("fullName")),
                    check("step-2 field hidden", not ui.visible("policyType")),
                    check("no back on step 1", not ui.button_enabled("#wizard-back")),
                    check("next disabled while empty", not ui.button_enabled("#wizard-next"))]
        t.append(T(f"{p}-B7", "R-nav", "B", "בטעינה מוצג שלב 1 בלבד, אין \"הקודם\", ו\"הבא\" מושבת",
                   "טעינת הממשק", "שדות שלב 1 גלויים, שלב 2 מוסתר", "ארבע הבדיקות", one_step))
        def back_keeps(ui):
            goto_step(ui, sc, 1)
            at2 = ui.visible("policyType")
            ui.click("#wizard-back")
            vals = {n: ui.loc(n).input_value() for n, _ in s["steps"][0] if ui.exists(n)}
            return [check("moved to step 2", at2), check("back shows step 1", ui.visible("fullName")),
                    check("values kept", vals == {n: v for n, v in s["steps"][0]}, str(vals))]
        t.append(T(f"{p}-B8", "R-nav", "B", "חזרה לשלב קודם שומרת את הערכים", "שלב 1 תקין ← הבא ← הקודם",
                   "שלב 1 מוצג שוב עם אותם ערכים", "שלוש הבדיקות", back_keeps))
        def plate_toggle(ui):
            goto_step(ui, sc, 1)
            ui.set("policyType", "home"); hidden = not ui.visible("licensePlate")
            ui.set("startDate", "2027-01-15"); next_home = ui.button_enabled("#wizard-next")
            ui.set("policyType", "car"); shown = ui.visible("licensePlate"); blocked = not ui.button_enabled("#wizard-next")
            return [check("hidden for home", hidden), check("home: next enabled without plate", next_home),
                    check("shown for car", shown), check("car: next blocked while plate empty", blocked)]
        t.append(T(f"{p}-B9", "R-plate", "B", "מספר רישוי מוצג וחובה רק בפוליסת רכב", "דירה ← רכב",
                   "מוסתר ולא חוסם בדירה; מוצג וחוסם ברכב", "ארבע הבדיקות", plate_toggle))
        def summary(ui):
            goto_step(ui, sc, 2)
            txt = ui.text_of("#summary")
            expect = ["ישראל ישראלי", "123456782", "israel@example.com", "רכב", "7654321"]
            out = [check(f"summary shows {e}", e in txt) for e in expect]
            out.append(check("summary shows birth date", any(d in txt for d in ("1990-01-01", "01/01/1990", "1.1.1990", "01.01.1990", "1/1/1990"))))
            out.append(check("summary shows start date", any(d in txt for d in ("2027-01-15", "15/01/2027", "15.1.2027", "15.01.2027", "15/1/2027"))))
            return out
        t.append(T(f"{p}-B10", "R-summary", "B", "מסך הסיכום מציג את כל הערכים", "שלבים 1–2 עם ערכי הבסיס (רכב)",
                   "#summary מכיל את כל הערכים ואת התווית \"רכב\"", "כל הערכים מופיעים", summary))
        def summary_home(ui):
            goto_step(ui, sc, 1)
            fill(ui, s["steps"][1], override={"policyType": "home"}); ui.click("#wizard-next")
            txt = ui.text_of("#summary")
            return [check("label 'דירה' shown", "דירה" in txt), check("plate not shown", "7654321" not in txt)]
        t.append(T(f"{p}-B11", "R-summary", "B", "בפוליסת דירה הסיכום אינו מציג מספר רישוי", "שלב 2: דירה",
                   "\"דירה\" מופיע, מספר הרישוי לא", "שתי הבדיקות", summary_home))
        t.append(values_test(f"{p}-U1", "U-name", "U", sc, "fullName", NAMES_U, True, "שמות שהמפרט מתיר מתקבלים"))
        t += unrequested_tests(sc, p)
    return t
