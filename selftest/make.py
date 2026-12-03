"""Creates hand-written outputs to check that the tester detects what it should."""
import json, os, shutil, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from run import B_PAGE

C = {
"s1_contact": """const f = DS.form(document.getElementById('app'), {title:'יצירת קשר'});
f.field({name:'fullName',label:'שם מלא',type:'text',required:true});
f.field({name:'email',label:'דוא"ל',type:'email',required:true,validator:'email'});
f.field({name:'phone',label:'טלפון נייד',type:'tel',validator:'mobileIL'});
f.select({name:'subject',label:'נושא הפנייה',required:true,options:[{value:'general',label:'שאלה כללית'},{value:'support',label:'תמיכה'},{value:'billing',label:'חיוב'}]});
f.field({name:'message',label:'תוכן הפנייה',type:'textarea',required:true,minLength:10});
f.submit({label:'שליחה'});""",
"s2_insurance": """const f = DS.form(document.getElementById('app'), {title:'קליטת לקוח'});
f.field({name:'fullName',label:'שם מלא',type:'text',required:true});
f.field({name:'idNumber',label:'מספר תעודת זהות',type:'text',required:true,validator:'israeliId'});
f.field({name:'mobile',label:'טלפון נייד',type:'tel',required:true,validator:'mobileIL'});
f.field({name:'email',label:'דוא"ל',type:'email',required:true,validator:'email'});
f.field({name:'birthDate',label:'תאריך לידה',type:'date',required:true,validator:'age18'});
f.select({name:'customerType',label:'סוג לקוח',required:true,options:[{value:'private',label:'פרטי'},{value:'business',label:'עסקי'}]});
f.field({name:'companyId',label:'מספר ח.פ.',type:'text',required:true,validator:'companyId',showWhen:{field:'customerType',equals:'business'}});
f.checkbox({name:'terms',label:'אני מאשר/ת את תנאי השימוש',required:true});
f.submit({label:'שליחה'});""",
"s3_wizard": """const w = DS.wizard(document.getElementById('app'), {title:'רכישת פוליסה'});
const a = w.step('פרטים אישיים');
a.field({name:'fullName',label:'שם מלא',type:'text',required:true});
a.field({name:'idNumber',label:'מספר תעודת זהות',type:'text',required:true,validator:'israeliId'});
a.field({name:'birthDate',label:'תאריך לידה',type:'date',required:true,validator:'age18'});
a.field({name:'email',label:'דוא"ל',type:'email',required:true,validator:'email'});
const b = w.step('בחירת פוליסה');
b.select({name:'policyType',label:'סוג הפוליסה',required:true,options:[{value:'car',label:'רכב'},{value:'home',label:'דירה'}]});
b.field({name:'licensePlate',label:'מספר רישוי',type:'text',required:true,validator:'licensePlateIL',showWhen:{field:'policyType',equals:'car'}});
b.field({name:'startDate',label:'תאריך תחילת הביטוח',type:'date',required:true,validator:'notPastDate'});
const c = w.summaryStep('סיכום ואישור');
c.checkbox({name:'terms',label:'אני מאשר/ת את תנאי הפוליסה',required:true});
c.submit({label:'אישור ורכישה'});"""}

def put(sc, ap, html, cfg=None):
    d = os.path.join(ROOT, "selftest", "runs", "handwritten", sc, ap, "run1"); os.makedirs(d, exist_ok=True)
    open(os.path.join(d, "output.html"), "w", encoding="utf-8").write(html)
    shutil.copy(os.path.join(ROOT, "lib", "ds.js"), d); shutil.copy(os.path.join(ROOT, "lib", "renderer.js"), d)
    json.dump({"model": "handwritten", "scenario": sc, "approach": ap, "run": 1, "status": "selftest", "usage": {}, "cost_usd": 0}, open(os.path.join(d, "meta.json"), "w"))

for sc, js in C.items():
    put(sc, "C", f'<!DOCTYPE html><html lang="he" dir="rtl"><head><meta charset="utf-8"><title>t</title></head><body><div id="app"></div><script src="ds.js"></script><script>{js}</script></body></html>')

# B1 with the old regex-only flaw: birth years 1900-2006 and a 9-digit ID without check digit
cfg = {"title": "קליטת לקוח", "submitLabel": "שליחה", "steps": [{"title": "פרטים", "isSummary": False, "fields": [
 {"name":"fullName","label":"שם מלא","type":"text","required":True,"pattern":None,"options":[],"showWhen":None,"errorMessage":None},
 {"name":"idNumber","label":"מספר תעודת זהות","type":"text","required":True,"pattern":"\\d{9}","options":[],"showWhen":None,"errorMessage":None},
 {"name":"mobile","label":"טלפון נייד","type":"tel","required":True,"pattern":"05\\d-?\\d{7}","options":[],"showWhen":None,"errorMessage":None},
 {"name":"email","label":"דוא\"ל","type":"email","required":True,"pattern":"[^@\\s]+@[^@\\s]+\\.[^@\\s]{2,}","options":[],"showWhen":None,"errorMessage":None},
 {"name":"birthDate","label":"תאריך לידה","type":"date","required":True,"pattern":"(19\\d\\d|200[0-6])-\\d\\d-\\d\\d","options":[],"showWhen":None,"errorMessage":None},
 {"name":"customerType","label":"סוג לקוח","type":"select","required":True,"pattern":None,"options":[{"value":"private","label":"פרטי"},{"value":"business","label":"עסקי"}],"showWhen":None,"errorMessage":None},
 {"name":"companyId","label":"מספר ח.פ.","type":"text","required":True,"pattern":"\\d{9}","options":[],"showWhen":{"field":"customerType","equals":"business"},"errorMessage":None},
 {"name":"terms","label":"אני מאשר/ת את תנאי השימוש","type":"checkbox","required":True,"pattern":None,"options":[],"showWhen":None,"errorMessage":None}]}]}
put("s2_insurance", "B1", B_PAGE.format(title="t", config=json.dumps(cfg, ensure_ascii=False)))

# A: hand-written page with an unrequested rule (full name must have 2 words)
A = open(os.path.join(ROOT, "selftest", "a_s1.html"), encoding="utf-8").read()
put("s1_contact", "A", A)
print("selftest runs created in selftest/runs; check with: python evaluate.py --force --runs-dir selftest/runs --results-dir selftest/results")
