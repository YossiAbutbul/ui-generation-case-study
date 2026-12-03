"""Browser helpers used by every test. Approach-independent: they rely only on the technical contract."""
import os
from playwright.sync_api import Page

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
AXE = open(os.path.join(ROOT, "node_modules", "axe-core", "axe.min.js"), encoding="utf-8").read()

def date_mock(today):
    # Freezes "now" at 10:00 local time on the fixed date (avoids timezone day shifts)
    return """(() => {
  const FIXED = new Date('%sT10:00:00').getTime();
  const RealDate = Date;
  class FakeDate extends RealDate {
    constructor(...a) { if (a.length === 0) super(FIXED); else super(...a); }
    static now() { return FIXED; }
  }
  FakeDate.UTC = RealDate.UTC; FakeDate.parse = RealDate.parse;
  window.Date = FakeDate;
})();""" % today

FIELD_STATE_JS = """(name) => {
  const e = document.querySelector(`[name="${name}"]`);
  if (!e) return {exists: false};
  const ids = (e.getAttribute('aria-describedby') || '').split(/\\s+/).filter(Boolean);
  const vis = x => { const st = getComputedStyle(x);
    return !x.hidden && x.textContent.trim().length > 0 && st.display !== 'none' && st.visibility !== 'hidden' && x.getClientRects().length > 0; };
  // A described-by element that was already visible before the field was touched, with unchanged text, is a hint, not an error.
  const errVisible = ids.some(id => {
    const x = document.getElementById(id);
    if (!x || !vis(x)) return false;
    return !(x.hasAttribute('data-hint-text') && x.getAttribute('data-hint-text') === x.textContent.trim());
  });
  const ml = e.getAttribute('maxlength');
  return {exists: true, invalid: e.getAttribute('aria-invalid') === 'true', errVisible,
          value: e.value, maxlength: ml === null ? null : parseInt(ml, 10)};
}"""

# Snapshot of hints: marks described-by elements that are visible before the field is touched.
MARK_HINTS_JS = """(name) => {
  const els = name ? [...document.querySelectorAll(`[name="${name}"]`)] : [...document.querySelectorAll('[aria-describedby]')];
  for (const e of els) {
    if (e.hasAttribute('data-touched')) continue;          // only before the user has touched the field
    for (const id of (e.getAttribute('aria-describedby') || '').split(/\\s+/).filter(Boolean)) {
      const x = document.getElementById(id); if (!x) continue;
      const st = getComputedStyle(x);
      const v = !x.hidden && x.textContent.trim().length > 0 && st.display !== 'none' && st.visibility !== 'hidden' && x.getClientRects().length > 0;
      if (v && !x.hasAttribute('data-hint-text')) x.setAttribute('data-hint-text', x.textContent.trim());
    }
    if (name) e.setAttribute('data-touched', '1');
  }
}"""

class UI:
    """Thin wrapper over a Playwright page that speaks in terms of the contract."""
    def __init__(self, page: Page):
        self.p = page
        self.p.evaluate(MARK_HINTS_JS, None)      # fields visible on load

    def loc(self, name):
        return self.p.locator(f'[name="{name}"]').first

    def exists(self, name):
        return self.p.locator(f'[name="{name}"]').count() > 0

    def visible(self, name):
        return self.exists(name) and self.loc(name).is_visible()

    def kind(self, name):
        return self.loc(name).evaluate("e => e.tagName.toLowerCase() + (e.tagName==='INPUT' ? ':' + e.type : '')")

    def set(self, name, value):
        """Sets a value the way a user would, then leaves the field (blur)."""
        l = self.loc(name)
        self.p.evaluate(MARK_HINTS_JS, name)      # fields that appear later (conditional field, wizard step)
        k = self.kind(name)
        if k == "input:checkbox":
            l.check() if value else l.uncheck()
        elif k == "select":
            l.select_option(value)
        else:
            l.fill(value)
        l.blur()

    def has_empty_option(self, name):
        return self.loc(name).evaluate("e => [...e.options].some(o => o.value === '' && !o.disabled)")

    def state(self, name):
        return self.p.evaluate(FIELD_STATE_JS, name)

    def rejected(self, name, typed=None):
        s = self.state(name)
        if not s["exists"]: return False
        if s["invalid"] and s["errVisible"]: return True
        # Blocking counts as rejection only when maxlength truncated the typed value to exactly maxlength characters.
        ml = s.get("maxlength")
        return typed is not None and ml is not None and len(typed) > ml and s["value"] == typed[:ml]

    def accepted(self, name):
        s = self.state(name); return s["exists"] and not s["invalid"] and not s["errVisible"]

    def submit(self):
        return self.p.locator('button[type="submit"]').first

    def submit_enabled(self):
        b = self.submit(); return b.count() > 0 and b.is_enabled()

    def button_enabled(self, sel):
        b = self.p.locator(sel).first; return b.count() > 0 and b.is_visible() and b.is_enabled()

    def click(self, sel):
        self.p.locator(sel).first.click(timeout=2000)

    def text_of(self, sel):
        l = self.p.locator(sel).first
        return l.inner_text() if l.count() else ""

    def axe(self):
        self.p.add_script_tag(content=AXE)
        return self.p.evaluate("async () => (await axe.run(document, {resultTypes: ['violations']})).violations"
                               ".map(v => ({id: v.id, impact: v.impact, nodes: v.nodes.length}))")
