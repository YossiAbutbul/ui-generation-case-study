/* ds.js – component library for the case study.
 * Every element the library creates carries a data-ds attribute,
 * so the tester can measure how much of a UI was built from the library.
 */
(function () {
  'use strict';

  // ---------- helpers ----------
  function el(tag, attrs, kind) {
    var e = document.createElement(tag);
    if (attrs) Object.keys(attrs).forEach(function (k) {
      if (attrs[k] === undefined || attrs[k] === null || attrs[k] === false) return;
      if (k === 'text') e.textContent = attrs[k];
      else e.setAttribute(k, attrs[k] === true ? '' : attrs[k]);
    });
    e.setAttribute('data-ds', kind || tag);
    return e;
  }

  function today() {
    var d = new Date();
    return new Date(d.getFullYear(), d.getMonth(), d.getDate());
  }

  function parseDate(v) {
    var m = /^(\d{4})-(\d{2})-(\d{2})$/.exec(v || '');
    if (!m) return null;
    var d = new Date(+m[1], +m[2] - 1, +m[3]);
    return (d.getMonth() === +m[2] - 1) ? d : null;
  }

  // ---------- validators ----------
  // Each validator returns true when the value is valid.
  var validators = {
    email: {
      test: function (v) { return /^[^\s@]+@[^\s@]+\.[^\s@]{2,}$/.test(v); },
      message: 'כתובת דוא"ל לא תקינה'
    },
    mobileIL: {
      test: function (v) { return /^05\d-?\d{7}$/.test(v); },
      message: 'מספר נייד לא תקין (לדוגמה 052-1234567)'
    },
    israeliId: {
      test: function (v) {
        if (!/^\d{9}$/.test(v)) return false;
        var sum = 0;
        for (var i = 0; i < 9; i++) {
          var n = (+v[i]) * ((i % 2) + 1);
          sum += n > 9 ? n - 9 : n;
        }
        return sum % 10 === 0;
      },
      message: 'מספר תעודת זהות לא תקין'
    },
    age18: {
      test: function (v) {
        var b = parseDate(v); if (!b) return false;
        var limit = new Date(b.getFullYear() + 18, b.getMonth(), b.getDate());
        return limit <= today();
      },
      message: 'יש להיות בן 18 לפחות'
    },
    companyId: {
      test: function (v) { return /^\d{9}$/.test(v); },
      message: 'מספר ח.פ. חייב לכלול 9 ספרות'
    },
    licensePlateIL: {
      test: function (v) { return /^\d{7,8}$/.test(v); },
      message: 'מספר רישוי חייב לכלול 7 או 8 ספרות'
    },
    notPastDate: {
      test: function (v) { var d = parseDate(v); return !!d && d >= today(); },
      message: 'התאריך לא יכול להיות לפני היום'
    }
  };

  // ---------- one field (input / textarea / select / checkbox) ----------
  function createControl(owner, opts) {
    var type = opts.type || 'text';
    var wrap = el('div', { 'class': 'ds-field' }, 'field');
    var control, label;
    var errId = opts.name + '-error';

    if (type === 'checkbox') {
      control = el('input', { type: 'checkbox', id: opts.name, name: opts.name }, 'checkbox');
      label = el('label', { 'for': opts.name, text: opts.label }, 'label');
      wrap.classList.add('ds-check');
      wrap.appendChild(control); wrap.appendChild(label);
    } else {
      label = el('label', { 'for': opts.name, text: opts.label }, 'label');
      if (type === 'select') {
        control = el('select', { id: opts.name, name: opts.name }, 'select');
        control.appendChild(el('option', { value: '', text: 'בחירה' }, 'option'));
        (opts.options || []).forEach(function (o) {
          control.appendChild(el('option', { value: o.value, text: o.label }, 'option'));
        });
      } else if (type === 'textarea') {
        control = el('textarea', { id: opts.name, name: opts.name, rows: 4 }, 'textarea');
      } else {
        control = el('input', { type: type, id: opts.name, name: opts.name }, 'input');
      }
      wrap.appendChild(label); wrap.appendChild(control);
    }
    var err = el('div', { id: errId, 'class': 'ds-error', hidden: true }, 'error');
    control.setAttribute('aria-describedby', errId);
    if (opts.required) control.setAttribute('aria-required', 'true');
    wrap.appendChild(err);

    var f = {
      name: opts.name, opts: opts, wrap: wrap, control: control, touched: false,
      visible: function () {
        if (!opts.showWhen) return true;
        var other = owner.root.byName[opts.showWhen.field];
        return !!other && other.visible() && other.value() === opts.showWhen.equals;
      },
      value: function () {
        return type === 'checkbox' ? (control.checked ? 'true' : '') : control.value.trim();
      },
      displayValue: function () {
        if (type === 'select') {
          var o = control.options[control.selectedIndex];
          return o && o.value ? o.textContent : '';
        }
        if (type === 'checkbox') return control.checked ? 'כן' : 'לא';
        return control.value;
      },
      error: function () {
        if (!f.visible()) return '';
        var v = f.value();
        if (!v) return opts.required ? (type === 'checkbox' ? 'יש לסמן את התיבה' : 'שדה חובה') : '';
        if (opts.minLength && v.length < opts.minLength) return opts.errorMessage || ('נדרשים לפחות ' + opts.minLength + ' תווים');
        if (opts.pattern) {
          var re; try { re = new RegExp('^(?:' + opts.pattern + ')$'); } catch (e) { re = null; }
          if (re && !re.test(v)) return opts.errorMessage || 'ערך לא תקין';
        }
        if (opts.validator) {
          var val = validators[opts.validator];
          if (val && !val.test(v)) return opts.errorMessage || val.message;
        }
        return '';
      },
      refresh: function () {
        var show = f.visible();
        wrap.hidden = !show;
        if (!show) { control.removeAttribute('aria-invalid'); err.hidden = true; return; }
        if (!f.touched) return;
        var e = f.error();
        control.setAttribute('aria-invalid', e ? 'true' : 'false');
        err.textContent = e; err.hidden = !e;
      }
    };
    var onChange = function () { owner.root.update(); };
    control.addEventListener('blur', function () { f.touched = true; owner.root.update(); });
    control.addEventListener('input', onChange);
    control.addEventListener('change', function () {
      if (type === 'checkbox' || type === 'select') f.touched = true;
      onChange();
    });
    return f;
  }

  // ---------- a container that can hold fields (form or wizard step) ----------
  function makeBuilder(root, body, stepIndex) {
    var b = { root: root, fields: [] };
    function add(opts) {
      var f = createControl(b, opts);
      f.step = stepIndex;
      body.appendChild(f.wrap);
      b.fields.push(f); root.fields.push(f); root.byName[f.name] = f;
      root.update();
      return b;
    }
    b.field = function (opts) { return add(opts); };
    b.select = function (opts) { opts.type = 'select'; return add(opts); };
    b.checkbox = function (opts) { opts.type = 'checkbox'; return add(opts); };
    b.submit = function (opts) {
      var btn = el('button', { type: 'submit', 'class': 'ds-submit', text: (opts && opts.label) || 'שליחה' }, 'submit');
      body.appendChild(btn); root.submitBtn = btn; root.update();
      return b;
    };
    return b;
  }

  function makeRoot(container, title) {
    var form = el('form', { 'class': 'ds-form', novalidate: true, dir: 'rtl' }, 'form');
    if (title) form.appendChild(el('h1', { text: title }, 'title'));
    var success = el('div', { id: 'success', 'class': 'ds-success', role: 'status', hidden: true, text: 'הטופס נשלח בהצלחה' }, 'success');
    var root = { form: form, fields: [], byName: {}, submitBtn: null, steps: null,
      validFields: function (list) { return list.every(function (f) { return !f.error(); }); },
      update: function () {
        root.fields.forEach(function (f) { f.refresh(); });
        if (root.submitBtn) root.submitBtn.disabled = !root.validFields(root.fields);
        if (root.onUpdate) root.onUpdate();
      }
    };
    form.addEventListener('submit', function (ev) {
      ev.preventDefault();
      root.fields.forEach(function (f) { f.touched = true; });
      root.update();
      if (root.validFields(root.fields)) { success.hidden = false; }
    });
    container.appendChild(form);
    container.appendChild(success);
    return root;
  }

  // ---------- public API ----------
  function form(container, opts) {
    opts = opts || {};
    var root = makeRoot(container, opts.title);
    return makeBuilder(root, root.form, 0);
  }

  function wizard(container, opts) {
    opts = opts || {};
    var root = makeRoot(container, opts.title);
    var steps = [], current = 0;
    var nav = el('div', { 'class': 'ds-nav' }, 'nav');
    var back = el('button', { type: 'button', id: 'wizard-back', text: 'הקודם' }, 'nav-back');
    var next = el('button', { type: 'button', id: 'wizard-next', text: 'הבא' }, 'nav-next');
    nav.appendChild(back); nav.appendChild(next);

    function show() {
      steps.forEach(function (s, i) { s.section.hidden = i !== current; });
      back.hidden = current === 0;
      next.hidden = current === steps.length - 1;
      if (steps[current] && steps[current].summary) renderSummary(steps[current].summary);
      root.update();
    }
    function stepFields(i) { return root.fields.filter(function (f) { return f.step === i; }); }
    root.onUpdate = function () {
      if (steps.length) next.disabled = !root.validFields(stepFields(current));
    };
    function renderSummary(box) {
      box.innerHTML = '';
      var dl = el('dl', null, 'summary-list');
      root.fields.forEach(function (f) {
        if (f.step >= current || !f.visible() || f.opts.type === 'checkbox') return;
        dl.appendChild(el('dt', { text: f.opts.label }, 'summary-label'));
        dl.appendChild(el('dd', { text: f.displayValue(), 'data-summary-field': f.name }, 'summary-value'));
      });
      box.appendChild(dl);
    }
    function addStep(title, isSummary) {
      var i = steps.length;
      var section = el('section', { 'class': 'ds-step', 'data-step': i + 1, hidden: true }, 'step');
      section.appendChild(el('h2', { text: title }, 'step-title'));
      var s = { section: section, summary: null };
      if (isSummary) { s.summary = el('div', { id: 'summary' }, 'summary'); section.appendChild(s.summary); }
      steps.push(s);
      root.form.insertBefore(section, nav.parentNode ? nav : null);
      if (!nav.parentNode) root.form.appendChild(nav);
      var b = makeBuilder(root, section, i);
      show();
      return b;
    }
    back.addEventListener('click', function () { if (current > 0) { current--; show(); } });
    next.addEventListener('click', function () {
      var list = stepFields(current);
      list.forEach(function (f) { f.touched = true; });
      root.update();
      if (root.validFields(list) && current < steps.length - 1) { current++; show(); }
    });
    // the submit button may live only in the last step: validity is checked over all fields
    return {
      step: function (title) { return addStep(title, false); },
      summaryStep: function (title) { return addStep(title, true); }
    };
  }

  // minimal shared styling
  var css = '[hidden]{display:none!important}.ds-form{font-family:Arial,sans-serif;max-width:520px;margin:24px auto;direction:rtl}' +
    '.ds-field{display:flex;flex-direction:column;margin-bottom:14px}.ds-check{flex-direction:row;gap:8px;align-items:center}' +
    '.ds-field label{font-weight:bold;margin-bottom:4px}.ds-field input,.ds-field select,.ds-field textarea{padding:6px;font-size:15px}' +
    '[aria-invalid="true"]{border:2px solid #c00}.ds-error{color:#c00;font-size:13px;margin-top:3px}' +
    '.ds-submit,.ds-nav button{padding:8px 18px;font-size:15px;margin-left:8px}button:disabled{opacity:.5}' +
    '.ds-success{max-width:520px;margin:12px auto;color:#060;font-weight:bold}';
  var style = document.createElement('style'); style.setAttribute('data-ds', 'style');
  style.textContent = css; (document.head || document.documentElement).appendChild(style);

  window.DS = { form: form, wizard: wizard, validators: validators };
})();
