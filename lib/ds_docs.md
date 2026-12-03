# תיעוד ספריית הרכיבים ds.js

הספרייה נטענת כך: `<script src="ds.js"></script>`. היא חושפת אובייקט גלובלי `DS`.
הספרייה כבר מממשת את כל הממשק הטכני המחייב: name/id, תוויות, aria-invalid, הודעות שגיאה עם aria-describedby, השבתת כפתור השליחה, אלמנט `#success`, הסתרת שדות מותנים, וכפתורי האשף `#wizard-next` / `#wizard-back` ומסך `#summary`.

## טופס בשלב אחד

```js
const f = DS.form(document.getElementById('app'), { title: 'כותרת הטופס' });
f.field({ name, label, type, required, validator, pattern, minLength, errorMessage, showWhen });
f.select({ name, label, options: [{ value, label }], required, showWhen });
f.checkbox({ name, label, required });
f.submit({ label: 'שליחה' });
```

## אשף רב-שלבי

```js
const w = DS.wizard(document.getElementById('app'), { title: 'כותרת' });
const s1 = w.step('כותרת שלב 1');      // מחזיר builder עם field / select / checkbox / submit
const s2 = w.step('כותרת שלב 2');
const s3 = w.summaryStep('סיכום');    // שלב שמציג אוטומטית את כל הערכים מהשלבים הקודמים
s3.checkbox({ name: 'terms', label: '...', required: true });
s3.submit({ label: 'אישור' });
```

## אפשרויות של שדה

| אפשרות | משמעות |
|---|---|
| `name` | השם הטכני (משמש גם כ-id) |
| `label` | התווית |
| `type` | `text`, `email`, `tel`, `date`, `textarea` (ב-field). ל-select ול-checkbox יש פונקציות נפרדות |
| `required` | `true` אם השדה חובה |
| `validator` | שם של validator מובנה (ראו טבלה) |
| `pattern` | ביטוי רגולרי שהערך כולו חייב להתאים לו |
| `minLength` | מספר תווים מינימלי |
| `errorMessage` | הודעת שגיאה מותאמת (אופציונלי) |
| `showWhen` | `{ field: 'שם שדה אחר', equals: 'ערך' }` – השדה מוצג (ונבדק) רק כשהשדה האחר שווה לערך |

## validators מובנים

| שם | בודק |
|---|---|
| `email` | כתובת דוא"ל תקינה |
| `mobileIL` | נייד ישראלי: 10 ספרות שמתחילות ב-05, מקף אופציונלי אחרי הספרה השלישית |
| `israeliId` | 9 ספרות עם ספרת ביקורת תקינה של תעודת זהות |
| `age18` | תאריך לידה של אדם בן 18 לפחות היום |
| `companyId` | 9 ספרות (ח.פ.) |
| `licensePlateIL` | 7 או 8 ספרות (מספר רישוי) |
| `notPastDate` | תאריך שאינו לפני היום |
