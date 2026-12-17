/* Moteur local du dashboard : remplace le service de données de claude.ai.
   Les données viennent de data.js (window.__DATA__), généré par update.py. */
(function (root) {
  var DATA = root.__DATA__ || {}, calcs = {}, cache = {}, draws = {}, onData = [];
  function hashParams() {
    var p = {}; (root.location.hash || '').replace(/^#/, '').split('&').forEach(function (kv) {
      if (!kv) return; var i = kv.indexOf('='); p[decodeURIComponent(kv.slice(0, i))] = decodeURIComponent(kv.slice(i + 1));
    }); return p;
  }
  var params = Object.assign({ ticker: 'TTE' }, hashParams());
  var dash = {
    colors: ['#3d8bff', '#f5a623', '#34c77b', '#e5484d'],
    data: function (id) {
      if (calcs[id]) {
        if (!(id in cache)) { var c = calcs[id]; cache[id] = c.fn.apply(null, c.inputs.map(function (i) { return dash.data(i).data; })); }
        return { status: 'ok', data: cache[id] };
      }
      if (DATA[id]) return { status: 'ok', data: DATA[id] };
      return { status: 'missing', data: [] };
    },
    calc: function (id, def) { calcs[id] = def; },
    loader: function () {},
    onData: function (fn) { onData.push(fn); },
    draw: function (name, fn) { if (fn) draws[name] = fn; else run(name); },
    params: function () { return Object.assign({}, params); },
    setParams: function (p) {
      Object.assign(params, p);
      try { history.replaceState(null, '', '#' + Object.keys(params).map(function (k) { return encodeURIComponent(k) + '=' + encodeURIComponent(params[k]); }).join('&')); } catch (e) {}
      runAll();
    },
    resetParams: function () { params = { ticker: 'TTE' }; runAll(); },
    setLink: function () {},
    refresh: function () {},
  };
  function run(name) {
    var d = draws[name]; if (!d || !root.document) return;
    root.document.querySelectorAll('[data-draw="' + name + '"]').forEach(function (el) {
      if (el.closest('[hidden]')) return;
      try {
        if (typeof d === 'function') d(el);
        else { if (!el.__made) { el.replaceChildren(); el.__made = { v: d.mount ? d.mount(el) : null }; } d.update && d.update(el, el.__made.v); }
      } catch (e) { console.error('Erreur dans le bloc « ' + name + ' » :', e); }
    });
  }
  function runAll() { onData.forEach(function (f) { f(); }); Object.keys(draws).forEach(run); }
  dash.__runAll = runAll;
  root.dash = dash;
  root.addEventListener('DOMContentLoaded', function () {
    runAll();
    document.querySelectorAll('.sa-tab').forEach(function (t) { t.addEventListener('click', function () { setTimeout(runAll, 0); }); });
    root.addEventListener('hashchange', function () { Object.assign(params, hashParams()); runAll(); });
  });
})(window);
