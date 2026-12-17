/* Mise en forme, sélection de l'action, onglets et dessins génériques (valeurs, listes, tableaux). */
(function () {
  var SA = window.SA;
  var nf = function (d) { return new Intl.NumberFormat('fr-FR', { minimumFractionDigits: d, maximumFractionDigits: d }); };
  var NF = [nf(0), nf(1), nf(2)];
  var sign = function (v, s) { return (v > 0 ? '+' : v < 0 ? '−' : '') + s; };
  var abs = function (v, d) { return NF[d].format(Math.abs(v)); };

  SA.ok = function (id) { var d = dash.data(id); return d.status === 'ok' ? d.data : null; };
  SA.tk = function () {
    var p = dash.params().ticker, co = SA.ok('companies') || [];
    if (p && co.some(function (c) { return c.ticker === p; })) return p;
    return co.length ? co[0].ticker : p || '';
  };
  SA.company = function () { var tk = SA.tk(); return (SA.ok('companies') || []).filter(function (c) { return c.ticker === tk; })[0] || {}; };
  SA.sym = function () { return SA.company().symbol || ''; };
  SA.mine = function (id) { var tk = SA.tk(), d = SA.ok(id); return d ? d.filter(function (r) { return r.ticker === tk; }) : null; };

  SA.fmt = function (v, kind) {
    if (v === null || v === undefined || v === '') return '—';
    if (kind === 'text' || kind === undefined) return String(v);
    var n = +v;
    if (isNaN(n)) return String(v);
    switch (kind) {
      case 'int': return NF[0].format(n);
      case 'd1': return NF[1].format(n);
      case 'd2': return NF[2].format(n);
      case 'd1s': return sign(n, abs(n, 1));
      case 'auto': return NF[Math.abs(n) >= 1000 || n === Math.round(n) ? 0 : Math.round(n * 10) === n * 10 ? 1 : 2].format(n);
      case 'pct0': return NF[0].format(n) + ' %';
      case 'pct1': return NF[1].format(n) + ' %';
      case 'pct2': return NF[2].format(n) + ' %';
      case 'pct0s': return sign(n, abs(n, 0)) + ' %';
      case 'pct1s': return sign(n, abs(n, 1)) + ' %';
      case 'sigma': return sign(n, abs(n, 1)) + ' σ';
      case 'x2': return NF[2].format(n) + 'x';
      case 'amt': return NF[Math.abs(n) < 10 ? 2 : 1].format(n);
      case 'bn': return NF[Math.abs(n) < 10 ? 2 : 1].format(n) + ' Md' + (SA.sym().length > 1 ? ' ' : '') + SA.sym();
      case 'money0': return NF[0].format(n) + ' ' + SA.sym();
      case 'money1': return NF[1].format(n) + ' ' + SA.sym();
      case 'money2': return NF[2].format(n) + ' ' + SA.sym();
      case 'score': return NF[0].format(n);
    }
    return String(v);
  };
  SA.mark = function (el, source, field, rowId) {
    el.setAttribute('data-source', source); el.setAttribute('data-field', field);
    if (rowId !== undefined) el.setAttribute('data-where', 'row_id=' + String(rowId).replace(/%/g, '%25').replace(/&/g, '%26').replace(/=/g, '%3D'));
    return el;
  };
  SA.el = function (tag, cls, text) { var e = document.createElement(tag); if (cls) e.className = cls; if (text !== undefined) e.textContent = text; return e; };
  SA.dashOut = function (el) { el.replaceChildren(document.createTextNode('—')); };

  // Une valeur : data-s (source), data-f (colonne), data-k (clé de ligne après le ticker), data-fmt.
  dash.draw('v', function (el) {
    var src = el.getAttribute('data-s'), rows = SA.ok(src);
    if (!rows) return SA.dashOut(el);
    var k = el.getAttribute('data-k'), id = SA.tk() + (k ? ':' + k : '');
    var row = rows.filter(function (r) { return r.row_id === id; })[0];
    if (!row) return SA.dashOut(el);
    var f = el.getAttribute('data-f'), span = SA.el('span', '', SA.fmt(row[f], el.getAttribute('data-fmt')));
    el.replaceChildren(SA.mark(span, src, f, id));
  });

  // Choix de l'action.
  dash.draw('ticker', function (sel) {
    var co = SA.ok('companies') || [];
    sel.replaceChildren.apply(sel, co.map(function (c) { return new Option(c.name + ' (' + c.ticker + ')', c.ticker); }));
    sel.value = SA.tk();
    sel.onchange = function () { dash.setParams({ ticker: sel.value }); };
  });

  // Liste de textes d'analyse : data-section.
  dash.draw('list', function (el) {
    var rows = SA.mine('analysis');
    if (!rows) return SA.dashOut(el);
    var sec = el.getAttribute('data-section');
    rows = rows.filter(function (r) { return r.section === sec; }).sort(function (a, b) { return a.rank - b.rank; });
    if (!rows.length) return SA.dashOut(el);
    el.replaceChildren.apply(el, rows.map(function (r) {
      var item = SA.el('div', 'sa-item sa-k-' + r.kind);
      item.appendChild(SA.mark(SA.el('div', 'sa-item-t', r.title), 'analysis', 'title', r.row_id));
      item.appendChild(SA.mark(SA.el('div', 'sa-item-x', r.text), 'analysis', 'text', r.row_id));
      if (r.status || r.source) {
        var meta = SA.el('div', 'sa-item-m');
        if (r.status) meta.appendChild(SA.mark(SA.el('span', 'sa-tag', r.status), 'analysis', 'status', r.row_id));
        if (r.source) meta.appendChild(SA.mark(SA.el('span', '', 'Source : ' + r.source), 'analysis', 'source', r.row_id));
        item.appendChild(meta);
      }
      return item;
    }));
  });

  // Corps de tableau : colonnes lues dans l'en-tête (data-field, data-fmt), filtre optionnel data-filter="col=valeur".
  dash.draw('rows', function (tbody) {
    var table = tbody.closest('table'), src = table.getAttribute('data-source'), rows = SA.mine(src);
    if (!rows) return tbody.replaceChildren();
    var flt = tbody.getAttribute('data-filter');
    if (flt) { var kv = flt.split('='); rows = rows.filter(function (r) { return String(r[kv[0]]) === kv[1]; }); }
    var ths = Array.prototype.slice.call(table.querySelectorAll('thead th'));
    if (!rows.length) {
      var none = SA.el('td', 'sa-td sa-td-l', 'Pas de données pour cette action.');
      none.colSpan = ths.length;
      var line = document.createElement('tr'); line.appendChild(none);
      return tbody.replaceChildren(line);
    }
    tbody.replaceChildren.apply(tbody, rows.map(function (r) {
      var tr = document.createElement('tr');
      tr.setAttribute('data-key', encodeURIComponent(r.row_id));
      ths.forEach(function (th, i) {
        var f = th.getAttribute('data-field'), kind = th.getAttribute('data-fmt'), v = r[f];
        var td = SA.el('td', 'sa-td' + (kind ? '' : ' sa-td-l') + (i === 0 ? ' sa-td-strong' : ''), SA.fmt(v, kind || 'text'));
        if (kind === 'score' && v !== null && v !== '') {
          var m = SA.el('span', 'sa-meter'), fill = SA.el('span', 'sa-meter-f');
          fill.style.width = Math.max(0, Math.min(100, +v * 20)) + '%'; m.appendChild(fill); td.appendChild(m);
        }
        if (r.is_self === '1' || r.is_self === 1) td.className += ' sa-td-strong';
        tr.appendChild(td);
      });
      return tr;
    }));
  });

  // Grille de sensibilité du scénario central.
  dash.draw('sens', function (el) {
    var rows = SA.mine('dcf_sensibilite'), tech = SA.mine('synthese_technique');
    if (!rows || !rows.length) return SA.dashOut(el);
    var price = tech && tech[0] ? tech[0].last : null;
    var uniq = function (k) { return rows.map(function (r) { return r[k]; }).filter(function (v, i, a) { return a.indexOf(v) === i; }).sort(function (a, b) { return a - b; }); };
    var ws = uniq('wacc'), gs = uniq('terminal_g'), t = SA.el('table', 'sa-sens'), head = document.createElement('tr');
    head.appendChild(SA.el('th', 'sa-sens-h', ''));
    gs.forEach(function (g) { head.appendChild(SA.el('th', 'sa-sens-h', SA.fmt(g, 'pct1'))); });
    t.appendChild(head);
    var mw = ws[Math.floor(ws.length / 2)], mg = gs[Math.floor(gs.length / 2)];
    ws.forEach(function (w) {
      var tr = document.createElement('tr');
      tr.appendChild(SA.el('th', 'sa-sens-h', SA.fmt(w, 'pct1')));
      gs.forEach(function (g) {
        var r = rows.filter(function (x) { return x.wacc === w && x.terminal_g === g; })[0];
        var td = SA.el('td', 'sa-sens-c' + (price === null ? '' : r.per_share >= price ? ' sa-sens-up' : ' sa-sens-dn') + (w === mw && g === mg ? ' sa-sens-mid' : ''), SA.fmt(r.per_share, 'int'));
        tr.appendChild(SA.mark(td, 'dcf_sensibilite', 'per_share', r.row_id));
      });
      t.appendChild(tr);
    });
    el.replaceChildren(t);
  });

  // Onglets : une section visible à la fois.
  var tabs = Array.prototype.slice.call(document.querySelectorAll('.sa-tab'));
  var pages = Array.prototype.slice.call(document.querySelectorAll('.sa [data-page]'));
  function show(id, link) {
    if (!pages.some(function (p) { return p.id === id; })) return;
    pages.forEach(function (p) { p.hidden = p.id !== id; });
    tabs.forEach(function (t) { t.setAttribute('aria-selected', t.getAttribute('data-tab') === id ? 'true' : 'false'); });
    if (link) dash.setLink(id);
  }
  tabs.forEach(function (t) { t.addEventListener('click', function () { show(t.getAttribute('data-tab'), true); }); });
  if (location.hash.length > 1) show(location.hash.slice(1), false);
  SA.show = show;

  // Couleur des pastilles de tendance et d'écart selon leur valeur.
  dash.onData(function () {
    var rows = SA.ok('synthese_technique'), tk = SA.tk(), row = rows ? rows.filter(function (r) { return r.ticker === tk; })[0] : null;
    document.querySelectorAll('.sa [data-tone]').forEach(function (chip) {
      var kind = chip.getAttribute('data-tone'), cls = 'sa-chip';
      if (row && kind === 'trend') cls += row.trend_pct >= 0 ? ' sa-chip-good' : ' sa-chip-bad';
      if (row && kind === 'gap') cls += row.sigma_gap >= 1 ? ' sa-chip-bad' : row.sigma_gap <= -1 ? ' sa-chip-good' : '';
      chip.className = cls;
    });
  });
})();
