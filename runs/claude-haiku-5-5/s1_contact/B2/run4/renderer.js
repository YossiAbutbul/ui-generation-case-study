/* renderer.js – turns the JSON produced in approaches B1/B2 into a UI built with ds.js.
 * B1 configs carry only `pattern`; B2 configs may also carry `validator` and `minLength`.
 * The renderer adds no validation logic of its own.
 */
(function () {
  'use strict';
  function addField(builder, f) {
    var opts = {
      name: f.name, label: f.label, type: f.type, required: !!f.required,
      pattern: f.pattern || null, errorMessage: f.errorMessage || null,
      showWhen: f.showWhen || null,
      options: (f.options || []).map(function (o) { return { value: o.value, label: o.label }; })
    };
    if (f.validator) opts.validator = f.validator;          // B2 only
    if (f.minLength) opts.minLength = f.minLength;          // B2 only
    if (f.type === 'select') builder.select(opts);
    else if (f.type === 'checkbox') builder.checkbox(opts);
    else builder.field(opts);
  }

  window.renderConfig = function (config, container) {
    var steps = config.steps || [];
    if (steps.length <= 1) {
      var form = DS.form(container, { title: config.title });
      (steps[0] ? steps[0].fields : []).forEach(function (f) { addField(form, f); });
      form.submit({ label: config.submitLabel });
      return;
    }
    var wiz = DS.wizard(container, { title: config.title });
    steps.forEach(function (s, i) {
      var b = s.isSummary ? wiz.summaryStep(s.title) : wiz.step(s.title);
      s.fields.forEach(function (f) { addField(b, f); });
      if (i === steps.length - 1) b.submit({ label: config.submitLabel });
    });
  };
})();
