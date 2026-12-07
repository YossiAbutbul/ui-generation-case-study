<div dir="rtl">

# פרטי שחזור הניסוי

הסקריפט `repro.py` יוצר את הקובץ הזה מיומני ההרצה. כל ערך בו נקרא מקבצי `request.json` ו-`meta.json` של ההרצות ולא הוזן ידנית.

בטבלאות הגישות מופיעות לפי המזהים שלהן: A היא ההנחיה החופשית, B1 הסכמה המוגבלת, B2 הסכמה המורחבת ו-C גישת ה-Grounding. גם התרחישים מופיעים לפי המזהים: `s1_contact` הוא הטופס הפשוט, `s2_insurance` הטופס עם התלויות ו-`s3_wizard` הממשק האינטראקטיבי הרב-שלבי.

## 1. מזהה המודל וגרסתו

| מודל שנתבקש | מודל שהוחזר בתשובת ה-API | הרצות |
|---|---|---|
| `claude-haiku-5-5` | `claude-haiku-5-5` | 60 |
| `claude-sonnet-5-5` | `claude-sonnet-5-5` | 60 |

המזהה נשלח בשדה `model` של כל בקשה, ללא כינוי (alias) וללא סיומת תאריך. הערך שבעמודה השנייה הוא שדה `model` שהוחזר בתשובת ה-API עצמה, ולכן הוא מאשר באיזה מודל בפועל טופלה כל בקשה.

## 2. תאריך ביצוע הניסוי

| מודל | הקריאה הראשונה (UTC) | הקריאה האחרונה (UTC) |
|---|---|---|
| `claude-haiku-5-5` | 2026-12-03T12:02:54 | 2026-12-03T12:28:43 |
| `claude-sonnet-5-5` | 2026-12-03T12:06:09 | 2026-12-03T12:35:53 |

בזמן הבדיקה התאריך בדפדפן נקבע ל-2026-12-01 בשעה 10:00, כך שבדיקות הגיל והתאריך לא תלויות ביום שבו מריצים את הבודק.

## 3. פרמטרי הדגימה והיצירה

| פרמטר | ערך | הערה |
|---|---|---|
| `max_tokens` | 32000 | כולל טוקני חשיבה |
| `output_config.effort` | medium | |
| `temperature`, `top_p`, `top_k` | לא נשלחו | ברירת המחדל של המודל |
| `thinking` | לא נשלח (ברירת מחדל: adaptive thinking) | טוקני החשיבה נספרים כטוקני פלט ומחויבים ככאלה |
| `system` | זהה בכל הבקשות | `prompts/system.md` |
| מספר הרצות לכל צירוף | 5 | בסדר משולב: הרצה k של כל הצירופים לפני הרצה k+1 |
| ניסיונות חוזרים | עד 5, רק על שגיאות תעבורה או API | פלט של המודל לא נדגם מחדש אף פעם |

סיבת העצירה בתשובות: `end_turn` (120).

סביבת ההרצה: Python 3.13.1, ‏anthropic SDK 2.16.0, ‏Windows-11-10.0.26300-SP0.

## 4. ממשק ההפעלה בכל אחת מהגישות

כל הגישות הופעלו דרך אותו ממשק, Anthropic Messages API (`POST /v1/messages`), בקריאה אחת בלי streaming ובאמצעות ה-SDK הרשמי ל-Python. לא השתמשתי בכלים (tools), באחזור, בזיכרון שיחה או ב-batch.

| גישה | תוכן הודעת המשתמש | `output_config.format` | איך הפלט הופך לדף שנבדק |
|---|---|---|---|
| הנחיה חופשית (A) | מפרט + ממשק טכני + הוראות פלט (`prompts/A.md`) | לא נשלח | מחולץ בלוק ```` ```html ```` מהטקסט ונשמר כקובץ |
| סכמה מוגבלת (B1) | מפרט + ממשק טכני + הוראות פלט (`prompts/B1.md`) | `json_schema` עם `schemas/b1.json` | ה-JSON מוטמע בדף קבוע שמפעיל את `renderer.js` |
| סכמה מורחבת (B2) | כמו B1, עם רשימת validators (`prompts/B2.md`) | `json_schema` עם `schemas/b2.json` | כמו B1 |
| Grounding (C) | מפרט + ממשק טכני + תיעוד הספרייה (`prompts/C.md`, `lib/ds_docs.md`) | לא נשלח | מחולץ בלוק ```` ```html ```` שטוען את `ds.js` |

אורך הקלט בפועל בטוקנים. הוא זהה בכל ההרצות של אותו צירוף.

| גישה | s1_contact | s2_insurance | s3_wizard |
|---|---|---|---|
| A | 1307 | 1499 | 1842 |
| B1 | 2607 | 2799 | 3142 |
| B2 | 3179 | 3371 | 3714 |
| C | 2465 | 2657 | 3000 |

## 5. סכמות ה-JSON המלאות כפי שנשלחו ל-API

הסכמות שלמטה נלקחו מקובץ `request.json` של הרצה אמיתית, כלומר מהגוף שנשלח ל-API. הסקריפט בודק שהסכמה זהה בכל ההרצות של אותה גישה.

### סכמה מוגבלת (B1), זהה ב-30 הרצות

<div dir="ltr">

```json
{
  "schema": {
    "additionalProperties": false,
    "properties": {
      "steps": {
        "description": "One step for a single-page form; several steps for a wizard.",
        "items": {
          "additionalProperties": false,
          "properties": {
            "fields": {
              "items": {
                "additionalProperties": false,
                "properties": {
                  "errorMessage": {
                    "anyOf": [
                      {
                        "type": "string"
                      },
                      {
                        "type": "null"
                      }
                    ]
                  },
                  "label": {
                    "type": "string"
                  },
                  "name": {
                    "description": "Technical name of the field (also used as id).",
                    "type": "string"
                  },
                  "options": {
                    "description": "For select fields only; empty array otherwise.",
                    "items": {
                      "additionalProperties": false,
                      "properties": {
                        "label": {
                          "type": "string"
                        },
                        "value": {
                          "type": "string"
                        }
                      },
                      "required": [
                        "value",
                        "label"
                      ],
                      "type": "object"
                    },
                    "type": "array"
                  },
                  "pattern": {
                    "anyOf": [
                      {
                        "description": "JavaScript regular expression the whole value must match (anchors are added automatically). Dates are matched in YYYY-MM-DD form. null if no pattern.",
                        "type": "string"
                      },
                      {
                        "type": "null"
                      }
                    ]
                  },
                  "required": {
                    "type": "boolean"
                  },
                  "showWhen": {
                    "anyOf": [
                      {
                        "additionalProperties": false,
                        "description": "Show (and validate) the field only when another field equals a value.",
                        "properties": {
                          "equals": {
                            "type": "string"
                          },
                          "field": {
                            "type": "string"
                          }
                        },
                        "required": [
                          "field",
                          "equals"
                        ],
                        "type": "object"
                      },
                      {
                        "type": "null"
                      }
                    ]
                  },
                  "type": {
                    "enum": [
                      "text",
                      "email",
                      "tel",
                      "date",
                      "textarea",
                      "select",
                      "checkbox"
                    ],
                    "type": "string"
                  }
                },
                "required": [
                  "name",
                  "label",
                  "type",
                  "required",
                  "pattern",
                  "options",
                  "showWhen",
                  "errorMessage"
                ],
                "type": "object"
              },
              "type": "array"
            },
            "isSummary": {
              "description": "true for a final step that shows a summary of all earlier values.",
              "type": "boolean"
            },
            "title": {
              "type": "string"
            }
          },
          "required": [
            "title",
            "isSummary",
            "fields"
          ],
          "type": "object"
        },
        "type": "array"
      },
      "submitLabel": {
        "type": "string"
      },
      "title": {
        "type": "string"
      }
    },
    "required": [
      "title",
      "steps",
      "submitLabel"
    ],
    "type": "object"
  },
  "type": "json_schema"
}
```

</div>

### סכמה מורחבת (B2), זהה ב-30 הרצות

<div dir="ltr">

```json
{
  "schema": {
    "additionalProperties": false,
    "properties": {
      "steps": {
        "description": "One step for a single-page form; several steps for a wizard.",
        "items": {
          "additionalProperties": false,
          "properties": {
            "fields": {
              "items": {
                "additionalProperties": false,
                "properties": {
                  "errorMessage": {
                    "anyOf": [
                      {
                        "type": "string"
                      },
                      {
                        "type": "null"
                      }
                    ]
                  },
                  "label": {
                    "type": "string"
                  },
                  "minLength": {
                    "anyOf": [
                      {
                        "description": "Minimum number of characters, or null.",
                        "type": "integer"
                      },
                      {
                        "type": "null"
                      }
                    ]
                  },
                  "name": {
                    "description": "Technical name of the field (also used as id).",
                    "type": "string"
                  },
                  "options": {
                    "description": "For select fields only; empty array otherwise.",
                    "items": {
                      "additionalProperties": false,
                      "properties": {
                        "label": {
                          "type": "string"
                        },
                        "value": {
                          "type": "string"
                        }
                      },
                      "required": [
                        "value",
                        "label"
                      ],
                      "type": "object"
                    },
                    "type": "array"
                  },
                  "pattern": {
                    "anyOf": [
                      {
                        "description": "JavaScript regular expression the whole value must match (anchors are added automatically). Dates are matched in YYYY-MM-DD form. null if no pattern.",
                        "type": "string"
                      },
                      {
                        "type": "null"
                      }
                    ]
                  },
                  "required": {
                    "type": "boolean"
                  },
                  "showWhen": {
                    "anyOf": [
                      {
                        "additionalProperties": false,
                        "description": "Show (and validate) the field only when another field equals a value.",
                        "properties": {
                          "equals": {
                            "type": "string"
                          },
                          "field": {
                            "type": "string"
                          }
                        },
                        "required": [
                          "field",
                          "equals"
                        ],
                        "type": "object"
                      },
                      {
                        "type": "null"
                      }
                    ]
                  },
                  "type": {
                    "enum": [
                      "text",
                      "email",
                      "tel",
                      "date",
                      "textarea",
                      "select",
                      "checkbox"
                    ],
                    "type": "string"
                  },
                  "validator": {
                    "anyOf": [
                      {
                        "description": "Built-in library validator: email, mobileIL (Israeli mobile), israeliId (9 digits + check digit), age18 (birth date of a person aged 18+ today), companyId (9 digits), licensePlateIL (7-8 digits), notPastDate (date not before today). null if none.",
                        "enum": [
                          "email",
                          "mobileIL",
                          "israeliId",
                          "age18",
                          "companyId",
                          "licensePlateIL",
                          "notPastDate"
                        ],
                        "type": "string"
                      },
                      {
                        "type": "null"
                      }
                    ]
                  }
                },
                "required": [
                  "name",
                  "label",
                  "type",
                  "required",
                  "pattern",
                  "options",
                  "showWhen",
                  "errorMessage",
                  "validator",
                  "minLength"
                ],
                "type": "object"
              },
              "type": "array"
            },
            "isSummary": {
              "description": "true for a final step that shows a summary of all earlier values.",
              "type": "boolean"
            },
            "title": {
              "type": "string"
            }
          },
          "required": [
            "title",
            "isSummary",
            "fields"
          ],
          "type": "object"
        },
        "type": "array"
      },
      "submitLabel": {
        "type": "string"
      },
      "title": {
        "type": "string"
      }
    },
    "required": [
      "title",
      "steps",
      "submitLabel"
    ],
    "type": "object"
  },
  "type": "json_schema"
}
```

</div>

## 6. תיאור אלגוריתמי של ה-Renderer ושל הבודק האוטומטי

### 6.1 ה-Renderer (`lib/renderer.js`, גישות B1 ו-B2)

ה-Renderer לא מוסיף לוגיקת תקינות משלו. הוא רק ממפה את ה-JSON לקריאות ל-API של `ds.js`.

<div dir="ltr">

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

</div>

### 6.2 כלל התקינות של שדה בספרייה (`lib/ds.js`, גישות B1, B2, C)

<div dir="ltr">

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

</div>

### 6.3 הבודק האוטומטי (`evaluate.py`, `tests/engine.py`, `tests/catalog.py`)

הבודק תלוי רק בממשק הטכני המחייב (`scenarios/contract.md`) ולא בגישה שיצרה את הדף.

<div dir="ltr">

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

</div>

סוגי הבדיקות בקטלוג:

| סוג | מה נבדק |
|---|---|
| S | מבנה: שדות, סוגי שדות, תוויות, אחידות מבנית וכפתור השליחה |
| A | נגישות: בדיקת axe-core, הפרות בדרגת serious או critical |
| V | ערכים תקינים ולא תקינים לכל כלל תקינות, כולל מקרי קצה |
| B | התנהגות: כפתור מושבת, כל שדה חובה בנפרד, שדות מותנים והמעברים ביניהם, ניווט בממשק הרב-שלבי ומסך הסיכום |
| U | ערכים שהמפרט מתיר ורק כלל שלא התבקש היה דוחה אותם |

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

סביבת הבודק: Python 3.13.1, Chromium 159.0.8154.6, Playwright 1.65.3, axe-core 4.14.1, OS Windows-11-10.0.26300-SP0.

## 7. עלות השימוש במודל

המחירים בדולרים למיליון טוקנים (API רגיל): `claude-haiku-5-5` קלט $0.10 ופלט $0.50, `claude-sonnet-5-5` קלט $2.00 ופלט $10.00. העלות מחושבת משדה `usage` שה-API החזיר בכל קריאה. טוקני החשיבה כלולים בטוקני הפלט.

| מודל | תרחיש | גישה | n | טוקני קלט (ממוצע) | טוקני פלט (ממוצע) | מתוכם חשיבה (ממוצע) | עלות כוללת |
|---|---|---|---|---|---|---|---|
| `claude-haiku-5-5` | s1_contact | A | 5 | 1,307 | 4,437 | 1,508 | $0.0117 |
| `claude-haiku-5-5` | s1_contact | B1 | 5 | 2,607 | 973 | 384 | $0.0037 |
| `claude-haiku-5-5` | s1_contact | B2 | 5 | 3,179 | 1,047 | 467 | $0.0042 |
| `claude-haiku-5-5` | s1_contact | C | 5 | 2,465 | 699 | 167 | $0.0030 |
| `claude-haiku-5-5` | s2_insurance | A | 5 | 1,499 | 9,003 | 4,578 | $0.0233 |
| `claude-haiku-5-5` | s2_insurance | B1 | 5 | 2,799 | 3,067 | 2,173 | $0.0091 |
| `claude-haiku-5-5` | s2_insurance | B2 | 5 | 3,371 | 1,512 | 646 | $0.0055 |
| `claude-haiku-5-5` | s2_insurance | C | 5 | 2,657 | 1,279 | 557 | $0.0045 |
| `claude-haiku-5-5` | s3_wizard | A | 5 | 1,842 | 16,165 | 10,295 | $0.0413 |
| `claude-haiku-5-5` | s3_wizard | B1 | 5 | 3,142 | 3,060 | 2,127 | $0.0092 |
| `claude-haiku-5-5` | s3_wizard | B2 | 5 | 3,714 | 1,574 | 637 | $0.0058 |
| `claude-haiku-5-5` | s3_wizard | C | 5 | 3,000 | 1,409 | 553 | $0.0050 |
| `claude-sonnet-5-5` | s1_contact | A | 5 | 1,307 | 2,329 | 0 | $0.1295 |
| `claude-sonnet-5-5` | s1_contact | B1 | 5 | 2,607 | 561 | 0 | $0.0541 |
| `claude-sonnet-5-5` | s1_contact | B2 | 5 | 3,179 | 561 | 0 | $0.0598 |
| `claude-sonnet-5-5` | s1_contact | C | 5 | 2,465 | 668 | 0 | $0.0581 |
| `claude-sonnet-5-5` | s2_insurance | A | 5 | 1,499 | 3,255 | 0 | $0.1777 |
| `claude-sonnet-5-5` | s2_insurance | B1 | 5 | 2,799 | 1,647 | 782 | $0.1103 |
| `claude-sonnet-5-5` | s2_insurance | B2 | 5 | 3,371 | 829 | 0 | $0.0752 |
| `claude-sonnet-5-5` | s2_insurance | C | 5 | 2,657 | 881 | 0 | $0.0706 |
| `claude-sonnet-5-5` | s3_wizard | A | 5 | 1,842 | 4,237 | 0 | $0.2303 |
| `claude-sonnet-5-5` | s3_wizard | B1 | 5 | 3,142 | 1,674 | 691 | $0.1151 |
| `claude-sonnet-5-5` | s3_wizard | B2 | 5 | 3,714 | 915 | 0 | $0.0829 |
| `claude-sonnet-5-5` | s3_wizard | C | 5 | 3,000 | 745 | 0 | $0.0673 |

- סה"כ `claude-haiku-5-5`: $0.1264
- סה"כ `claude-sonnet-5-5`: $1.2309
- סה"כ הניסוי: $1.3573

## 8. האם גישות הסכמה (B1 ו-B2) הופעלו בתנאים שקולים לשאר הגישות

הסקריפט משווה בין גופי כל הבקשות שנשלחו:

| תנאי | זהה בכל ההרצות? |
|---|---|
| אותו endpoint ואותו SDK (Messages API) | כן |
| אותו מודל בתוך כל מודל שנבדק | כן |
| אותו `max_tokens` | כן |
| אותו `effort` | כן |
| אותה הודעת `system` | כן |
| פרמטרי דגימה בברירת מחדל (לא נשלחו) | כן |
| שדות הבקשה | `max_tokens`, `messages`, `model`, `output_config`, `system` |

ההבדל היחיד בין הבקשות הוא תוכן הודעת המשתמש והשדה `output_config.format`. השדה נשלח רק בחלק מהגישות: A: לא נשלח, B1: נשלח, B2: נשלח, C: לא נשלח.

כשהשדה `output_config.format` נשלח (B1 ו-B2), ה-API מגביל את הפענוח בצד השרת כך שהפלט תואם לסכמה (Structured Outputs). זה מנגנון הגבלת הפענוח שתואר בסעיף 5.2, והוא ההבדל המכוון בין הגישות ולא הבדל בתנאי ההרצה. בהנחיה החופשית וב-Grounding המודל מייצר טקסט חופשי, והקוד מחולץ ממנו בביטוי רגולרי קבוע.

יש שני הבדלים נוספים שלא קשורים למנגנון היצירה, וצריך לזכור אותם כשמפרשים את התוצאות. הראשון הוא אורך ההקשר: הקלט של C ושל B1/B2 ארוך מזה של A, כי הוא כולל את תיעוד הספרייה או את הסכמה (ראו סעיף 4). השני הוא קוד שנכתב מראש: B1, B2 ו-C נשענות על `ds.js` (ו-B1/B2 גם על `renderer.js`), ו-A לא. לכן ההשוואה בין A לשאר הגישות היא השוואה בין מערכות שלמות, וההשוואות המבוקרות הן B1 מול B2 (רק הייצוג משתנה) ו-B2 מול C (רק המנגנון משתנה, על אותה תשתית).


</div>
