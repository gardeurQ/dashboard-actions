/* Onglet « Vue d'ensemble » : score, indicateurs clés, résultats, qualité, juste valeur, valorisation.
   Les chiffres viennent de data/overview.json (calculé par tools/overview.py, mêmes notes que le rapport). */
(function () {
  var SA = window.SA, NS = 'http://www.w3.org/2000/svg';
  var C_REV = '#5b8def', C_NI = '#b07f28';   // palette validée (fond sombre) : chiffre d'affaires, résultat net
  var nf = function (d) { return new Intl.NumberFormat('fr-FR', { minimumFractionDigits: d, maximumFractionDigits: d }); };
  function ok(v) { return v !== null && v !== undefined && v !== '' && !isNaN(+v); }
  function pct(v, d, s) { return ok(v) ? (s && v > 0 ? '+' : '') + nf(d === undefined ? 1 : d).format(v) + ' %' : '—'; }
  function x(v) { return ok(v) ? nf(1).format(v) + 'x' : '—'; }
  function num(v, d) { return ok(v) ? nf(d || 0).format(v) : '—'; }
  function money(v) { return ok(v) ? nf(v >= 1000 ? 0 : 2).format(v) + ' ' + SA.sym() : '—'; }
  function bigM(v) { if (!ok(v)) return '—'; if (+v === 0) return '0'; var a = Math.abs(v), q = a >= 1000 ? v / 1000 : v, d = a >= 1000 && a < 10000 && Math.round(q) !== q ? 1 : 0; return nf(d).format(q) + (a >= 1000 ? ' Md' : ' M'); }
  var el = SA.el;
  function svg(tag, attrs) { var e = document.createElementNS(NS, tag); for (var k in attrs) e.setAttribute(k, attrs[k]); return e; }
  function div(cls, kids) { var d = el('div', cls); (kids || []).forEach(function (k) { if (k) d.appendChild(typeof k === 'string' ? document.createTextNode(k) : k); }); return d; }

  // infobulle partagée
  var tip = null;
  function showTip(e, text) {
    if (!tip) { tip = el('div', 'ov-tip'); document.body.appendChild(tip); }
    tip.textContent = text; tip.hidden = false;
    var r = tip.getBoundingClientRect(), xx = e.clientX + 14, yy = e.clientY - r.height - 10;
    if (xx + r.width > innerWidth - 8) xx = e.clientX - r.width - 14;
    if (yy < 8) yy = e.clientY + 16;
    tip.style.left = xx + 'px'; tip.style.top = yy + 'px';
  }
  function hideTip() { if (tip) tip.hidden = true; }
  function hover(node, text) {
    node.addEventListener('mousemove', function (e) { showTip(e, text); });
    node.addEventListener('mouseleave', hideTip);
    node.setAttribute('tabindex', '0'); node.setAttribute('aria-label', text);
    node.addEventListener('focus', function () { var r = node.getBoundingClientRect(); showTip({ clientX: r.left + r.width / 2, clientY: r.top }, text); });
    node.addEventListener('blur', hideTip);
  }

  function dots(score, cls) {   // note sur 10 → 5 pastilles
    var d = el('span', 'ov-dots ' + (cls || '')), n = ok(score) ? Math.round(score / 2) : 0;
    for (var i = 0; i < 5; i++) d.appendChild(el('i', i < n ? 'on' : ''));
    d.setAttribute('aria-label', ok(score) ? 'note ' + nf(1).format(score) + ' sur 10' : 'non noté');
    d.title = ok(score) ? nf(1).format(score) + ' / 10' : 'non noté';
    return d;
  }
  function tile(value, label, cls, why) {
    var nc = value === '—' && why;
    var t = div('ov-tile ' + (cls || ''), [el('div', 'ov-tv' + (nc ? ' ov-nc' : ''), nc ? 'Non calculable' : value), el('div', 'ov-tl', label)]);
    if (nc) t.appendChild(el('div', 'ov-why', why));
    return t;
  }
  function group(title, score, cls, tiles) {
    var h = div('ov-gh', [el('span', 'ov-gt ' + cls, title), dots(score, cls)]);
    return div('ov-group', [h, div('ov-tiles', tiles)]);
  }
  function ans(n, word) { return n ? ' (' + n + ' an' + (n > 1 ? 's' : '') + ')' : ''; }

  // ------------------------------------------------------------------ en-tête : score, pastilles, thèse
  function hero(o, co) {
    var ring = svg('svg', { viewBox: '0 0 120 120', class: 'ov-ring', role: 'img', 'aria-label': 'Note globale ' + num(o.score, 1) + ' sur 10' });
    var r = 50, L = 2 * Math.PI * r, f = ok(o.score) ? o.score / 10 : 0;
    ring.appendChild(svg('circle', { cx: 60, cy: 60, r: r, fill: 'none', stroke: 'rgba(255,255,255,.08)', 'stroke-width': 9 }));
    ring.appendChild(svg('circle', { cx: 60, cy: 60, r: r, fill: 'none', stroke: 'var(--sa-gold)', 'stroke-width': 9, 'stroke-linecap': 'round',
      'stroke-dasharray': (L * f) + ' ' + L, transform: 'rotate(-90 60 60)' }));
    var t1 = svg('text', { x: 60, y: 62, 'text-anchor': 'middle', class: 'ov-ring-v' }); t1.textContent = num(o.score, 1);
    var t2 = svg('text', { x: 60, y: 82, 'text-anchor': 'middle', class: 'ov-ring-s' }); t2.textContent = 'sur 10';
    ring.appendChild(t1); ring.appendChild(t2);
    var scoreBox = div('ov-score', [ring, el('div', 'ov-score-cap', 'Note globale'), el('div', 'ov-score-sub', "Fenêtre d'entrée : " + num(o.entry100, 0) + ' / 100')]);

    var b = o.badges || {};
    function badge(label, value, n, max, kind) {
      var marks = el('span', 'ov-marks ov-' + kind);
      for (var i = 0; i < max; i++) marks.appendChild(el('i', i < n ? 'on' : ''));
      return div('ov-badge', [el('span', 'ov-bl', label), marks, el('b', '', value || '—')]);
    }
    var badges = div('ov-badges', [
      badge('Avantage concurrentiel', b.moat, b.moat_n || 0, 3, 'shield'),
      badge('Allocation du capital', b.alloc, b.alloc_n || 0, 3, 'coin'),
      badge('Dividende', b.div, b.div_n || 0, 5, 'bar')]);
    var th = div('ov-thesis', [el('div', 'ov-thesis-t', o.thesis_title || co.verdict_line || ''), el('p', 'ov-thesis-p', o.thesis_text || '')]);
    return div('sa-card ov-hero', [div('ov-hero-main', [badges, th]), scoreBox]);
  }

  // ------------------------------------------------------------------ indicateurs clés
  function keyStats(o) {
    var g = o.growth || {}, p = o.profit || {}, d = o.div || {}, h = o.health || {}, gy = o.growth_why || {};
    var fl = o.filled || [], per = function (k) { return fl.indexOf(k) >= 0 ? ' (dernier exercice)' : ' (12 mois)'; };
    var spread = ok(p.roic) && ok(p.wacc) ? p.roic - p.wacc : null;
    var dyLabel = ok(d.yield) && d.yield > 0;
    var card = div('sa-card ov-key', [div('sa-card-head', [el('h2', 'sa-h2', 'Indicateurs clés')]),
      group('Croissance', g.score, 'c-g', [
        tile(pct(g.rev_long), "Chiffre d'affaires, par an" + ans(g.rev_long_n), '', gy.rev_long),
        tile(pct(g.eps), 'BPA, par an' + ans(g.eps_n), '', gy.eps),
        tile(pct(g.rev_short), "Chiffre d'affaires, par an" + ans(g.rev_short_n), '', gy.rev_short),
        tile(pct(g.fcf), 'Cash-flow libre, par an' + ans(g.fcf_n), '', gy.fcf)]),
      group('Rentabilité', p.score, 'c-p', [
        tile(pct(p.net_margin), 'Marge nette' + per('net_margin')),
        tile(pct(p.roic), 'ROIC' + (fl.indexOf('roic') >= 0 ? ' (dernier exercice)' : '') + ' · coût du capital ' + pct(p.wacc, 1)),
        tile(pct(p.roe), 'ROE' + per('roe')),
        tile(pct(p.op_margin), 'Marge opérationnelle' + per('op_margin'))]),
      group("Retour à l'actionnaire", d.score, 'c-d', [
        tile(dyLabel ? pct(d.yield) : 'Aucun', 'Rendement du dividende'),
        tile(dyLabel ? pct(d.growth) : 'Sans objet', dyLabel ? 'Croissance des dividendes versés' + ans(d.growth_n) : 'Croissance du dividende (pas de dividende actuellement)'),
        tile(!dyLabel ? 'Sans objet' : ok(d.payout) ? pct(d.payout, 0) : d.uncovered_loss ? 'Non couvert' : '—', d.uncovered_loss ? 'Part du bénéfice distribuée : perte sur 12 mois, dividende payé sur les réserves' : 'Part du bénéfice distribuée'),
        tile(pct(d.buyback_yield), 'Rachats d’actions (en % de la capitalisation)')]),
      group('Solidité financière', h.score, 'c-h', [
        tile(ok(h.net_debt) ? (h.net_debt <= 0 ? bigM(-h.net_debt) + ' ' + SA.sym() : bigM(h.net_debt) + ' ' + SA.sym()) : '—', ok(h.net_debt) && h.net_debt <= 0 ? 'Trésorerie nette (plus de cash que de dette)' : 'Dette nette'),
        tile(x(h.debt_ebitda), 'Dette / EBITDA'),
        tile(ok(h.debt_equity) ? nf(0).format(h.debt_equity * 100) + ' %' : '—', 'Dette / fonds propres'),
        tile(ok(h.current) ? nf(2).format(h.current) : '—', 'Liquidité générale')])]);
    card.appendChild(el('p', 'sa-note', 'Pastilles : notes sur 10 du rapport, arrondies à la demi-note (5 pastilles = 10/10). « Par an » = croissance annuelle moyenne sur la période indiquée.' + (spread !== null ? ' Écart ROIC − coût du capital : ' + pct(spread, 1, true).replace(' %', ' pts') + '.' : '')));
    return card;
  }

  // ------------------------------------------------------------------ résultats annuels (barres, un seul axe)
  function results(o) {
    var est = ((o.estimates || {}).years || []).filter(function (r) { return ok(r.revenue); }).map(function (r) {
      return { period: r.period, revenue: r.revenue, net_income: r.net_income, net_margin: ok(r.net_income) ? 100 * r.net_income / r.revenue : null, est: true };
    });
    var rows = (o.results || []).filter(function (r) { return ok(r.revenue); }).concat(est);
    var card = div('sa-card ov-res', [div('sa-card-head', [el('h2', 'sa-h2', 'Résultats financiers'), el('span', 'sa-note', 'en ' + SA.sym() + ', par exercice')])]);
    if (!rows.length) { card.appendChild(el('p', 'sa-note', 'Pas de chiffres annuels.')); return card; }
    var W = 560, H = 250, ml = 48, mr = 8, mt = 22, mb = 46;
    var vals = []; rows.forEach(function (r) { vals.push(+r.revenue); if (ok(r.net_income)) vals.push(+r.net_income); });
    var hi = Math.max.apply(null, vals.concat([0])), lo = Math.min.apply(null, vals.concat([0]));
    var step = Math.pow(10, Math.floor(Math.log10(Math.max(hi - lo, 1)))), span = (hi - lo) / step;
    step *= span > 5 ? 2 : span > 2.5 ? 1 : 0.5;
    var top = Math.ceil(hi / step) * step, bot = Math.floor(lo / step) * step;
    var y = function (v) { return mt + (top - v) / (top - bot) * (H - mt - mb); };
    var s = svg('svg', { viewBox: '0 0 ' + W + ' ' + H, class: 'ov-chart', role: 'img', 'aria-label': "Chiffre d'affaires et résultat net par exercice" });
    for (var t = bot; t <= top + 1e-9; t += step) {
      s.appendChild(svg('line', { x1: ml, x2: W - mr, y1: y(t), y2: y(t), stroke: t === 0 ? 'rgba(255,255,255,.28)' : 'rgba(255,255,255,.07)', 'stroke-width': 1 }));
      var lab = svg('text', { x: ml - 6, y: y(t) + 4, 'text-anchor': 'end', class: 'ov-ax' }); lab.textContent = bigM(t); s.appendChild(lab);
    }
    var band = (W - ml - mr) / rows.length, bw = Math.min(22, band * 0.3);
    var defs = svg('defs', {});
    [['hatch-rev', C_REV], ['hatch-ni', C_NI]].forEach(function (h) {
      var pat = svg('pattern', { id: h[0], width: 6, height: 6, patternUnits: 'userSpaceOnUse', patternTransform: 'rotate(45)' });
      pat.appendChild(svg('rect', { width: 6, height: 6, fill: h[1], 'fill-opacity': .25 }));
      pat.appendChild(svg('rect', { width: 3, height: 6, fill: h[1] }));
      defs.appendChild(pat);
    });
    s.appendChild(defs);
    function bar(cx, v, color, label) {
      var y0 = y(0), y1 = y(v), hgt = Math.max(1, Math.abs(y0 - y1)), top_ = Math.min(y0, y1), r = Math.min(4, hgt / 2);
      // extrémité arrondie côté données, carrée côté base
      var d = v >= 0
        ? 'M' + (cx) + ',' + y0 + 'V' + (top_ + r) + 'Q' + cx + ',' + top_ + ' ' + (cx + r) + ',' + top_ + 'H' + (cx + bw - r) + 'Q' + (cx + bw) + ',' + top_ + ' ' + (cx + bw) + ',' + (top_ + r) + 'V' + y0 + 'Z'
        : 'M' + cx + ',' + y0 + 'V' + (y0 + hgt - r) + 'Q' + cx + ',' + (y0 + hgt) + ' ' + (cx + r) + ',' + (y0 + hgt) + 'H' + (cx + bw - r) + 'Q' + (cx + bw) + ',' + (y0 + hgt) + ' ' + (cx + bw) + ',' + (y0 + hgt - r) + 'V' + y0 + 'Z';
      var p = svg('path', { d: d, fill: color, class: 'ov-bar' }); hover(p, label); s.appendChild(p);
    }
    rows.forEach(function (r, i) {
      var c = ml + band * i + band / 2, ttmRow = !r.est && !/^\d+$/.test(String(r.period));
      var tag = r.est ? ' (estimation moyenne des analystes)' : '';
      bar(c - bw - 1, +r.revenue, r.est ? 'url(#hatch-rev)' : C_REV, r.period + " · chiffre d'affaires : " + bigM(r.revenue) + ' ' + SA.sym() + tag);
      if (ok(r.net_income)) bar(c + 1, +r.net_income, r.est ? 'url(#hatch-ni)' : C_NI, r.period + ' · résultat net : ' + bigM(r.net_income) + ' ' + SA.sym() + ' (marge nette ' + pct(r.net_margin) + ')' + (r.est ? ' (BPA moyen attendu × nombre d\u2019actions)' : ''));
      var lx = svg('text', { x: c, y: H - mb + 16, 'text-anchor': 'middle', class: 'ov-ax' + (ttmRow ? ' ov-ax-b' : '') }); lx.textContent = ttmRow ? '12 mois' : r.est ? "'" + String(r.period).slice(2) : "'" + String(r.period).slice(2); s.appendChild(lx);
      var lm = svg('text', { x: c, y: H - mb + 34, 'text-anchor': 'middle', class: 'ov-ax ov-ax-m' }); lm.textContent = pct(r.net_margin, 0); s.appendChild(lm);
    });
    var cap = svg('text', { x: ml - 6, y: H - mb + 34, 'text-anchor': 'end', class: 'ov-ax ov-ax-m' }); cap.textContent = 'marge'; s.appendChild(cap);
    card.appendChild(s);
    var last = rows.filter(function (r) { return !r.est; }).slice(-1)[0];
    var legend = div('ov-legend', [div('', [el('i', 'sw'), "Chiffre d'affaires"]), div('', [el('i', 'sw'), 'Résultat net'])]);
    if (est.length) legend.appendChild(div('', [el('i', 'sw sw-h'), 'Estimations (e) : moyenne des analystes']));
    legend.children[0].firstChild.style.background = C_REV; legend.children[1].firstChild.style.background = C_NI;
    card.appendChild(legend);
    card.appendChild(el('p', 'sa-note', 'Dernière période (' + (last.period === '12 mois' ? '12 derniers mois' : last.period) + ') : chiffre d’affaires ' + bigM(last.revenue) + ' ' + SA.sym() + ', résultat net ' + bigM(last.net_income) + ' ' + SA.sym() + '. La ligne « marge » donne la marge nette de chaque période ; survolez une barre pour le détail.'));
    return card;
  }

  // ------------------------------------------------------------------ qualité
  function slider(label, score, value) {
    var track = div('ov-track', [el('i', 'ov-knob')]);
    if (ok(score)) track.firstChild.style.left = Math.max(0, Math.min(100, score * 10)) + '%'; else track.firstChild.hidden = true;
    var row = div('ov-slider', [div('ov-sl-h', [el('span', '', label), el('b', '', value)]), track]);
    hover(track, label + ' : ' + value + (ok(score) ? ' (note ' + nf(1).format(score) + '/10)' : ''));
    return row;
  }
  function interp(v, pts) { if (!ok(v)) return null; if (v <= pts[0][0]) return pts[0][1]; for (var i = 1; i < pts.length; i++) if (v <= pts[i][0]) { var a = pts[i - 1], b = pts[i]; return a[1] + (b[1] - a[1]) * (v - a[0]) / (b[0] - a[0]); } return pts[pts.length - 1][1]; }
  function scoreRow(name, value, pos, label, help, detail, adj) {
    var track = div('ov-track', [el('i', 'ov-knob')]);
    if (ok(pos)) track.firstChild.style.left = Math.max(0, Math.min(100, pos * 10)) + '%'; else track.firstChild.hidden = true;
    hover(track, name + ' : ' + value + (label ? ' — ' + label : '') + (detail ? '\n' + detail : ''));
    var right = el('span', 'ov-sv'); right.appendChild(el('b', '', value));
    if (adj) right.appendChild(el('span', 'ov-adj ' + adj[1], adj[0]));
    return div('ov-score-row', [div('ov-sl-h', [el('span', 'ov-sn', name), right]), track,
      el('div', 'ov-sr-l', (label ? label.charAt(0).toUpperCase() + label.slice(1) + '. ' : '') + help)]);
  }
  function quality(o) {
    var q = o.quality || {}, p = o.profit || {}, sc = o.scores || {};
    var conv = q.conversion, r = 46, L = 2 * Math.PI * r, f = ok(conv) ? Math.max(0, Math.min(1, conv / 100)) : 0;
    var ring = svg('svg', { viewBox: '0 0 120 120', class: 'ov-ring ov-ring-s2', role: 'img', 'aria-label': 'Conversion du bénéfice en cash ' + pct(conv, 0) });
    ring.appendChild(svg('circle', { cx: 60, cy: 60, r: r, fill: 'none', stroke: 'rgba(255,255,255,.08)', 'stroke-width': 8 }));
    if (f > 0) ring.appendChild(svg('circle', { cx: 60, cy: 60, r: r, fill: 'none', stroke: conv >= 80 ? 'var(--sa-green)' : 'var(--sa-orange)', 'stroke-width': 8, 'stroke-linecap': 'round', 'stroke-dasharray': (L * f) + ' ' + L, transform: 'rotate(-90 60 60)' }));
    var tv = svg('text', { x: 60, y: 67, 'text-anchor': 'middle', class: 'ov-ring-v2' }); tv.textContent = ok(conv) ? nf(0).format(conv) + ' %' : 'n.c.'; ring.appendChild(tv);
    var spread = ok(p.roic) && ok(p.wacc) ? p.roic - p.wacc : null;
    var rw = div('ov-roic', [div('ov-sl-h', [el('span', '', 'ROIC face au coût du capital'), el('b', spread === null ? '' : spread >= 0 ? 'pos' : 'neg', spread === null ? '—' : pct(spread, 1, true).replace(' %', ' pts'))])]);
    var bar = div('ov-rbar'), mx = Math.max(ok(p.roic) ? p.roic : 0, ok(p.wacc) ? p.wacc : 0, 1) * 1.05;
    if (ok(p.roic)) { var fill = el('i', 'ov-rfill ' + (spread >= 0 ? 'pos' : 'neg')); fill.style.width = Math.max(0, p.roic) / mx * 100 + '%'; bar.appendChild(fill); }
    if (ok(p.wacc)) { var wk = el('i', 'ov-rwacc'); wk.style.left = p.wacc / mx * 100 + '%'; bar.appendChild(wk); }
    hover(bar, 'ROIC ' + pct(p.roic) + ' · coût du capital (taux du scénario central) ' + pct(p.wacc));
    rw.appendChild(bar);
    rw.appendChild(div('ov-rleg', [el('span', '', 'ROIC ' + pct(p.roic)), el('span', '', '│ coût du capital ' + pct(p.wacc))]));

    var left;
    if (sc.status === 'ok') {
      var det = (sc.piotroski_detail || []).map(function (t) { return (t.ok === null ? '·  ' : t.ok ? '✓  ' : '✗  ') + t.test; }).join('\n');
      left = div('ov-q-left', [
        scoreRow('Piotroski F-Score', ok(sc.piotroski) ? sc.piotroski + ' / 9' : '—', ok(sc.piotroski) ? sc.piotroski / 9 * 10 : null, sc.piotroski_label,
          '9 tests de santé et de progrès sur un an (survolez pour le détail).', det, sc.piotroski_adj),
        scoreRow('Beneish M-Score', ok(sc.beneish) ? nf(2).format(sc.beneish) : '—', interp(sc.beneish, [[-3.5, 10], [-2.22, 6.5], [-1.78, 3.5], [-1, 0]]), sc.beneish_label,
          'Plus il est bas, moins les comptes ressemblent à des comptes « embellis ».' + ((sc.beneish_missing || []).length ? ' Indices neutralisés faute de données : ' + sc.beneish_missing.join(', ') + '.' : ''), null, sc.beneish_adj),
        scoreRow('Altman Z-Score', ok(sc.altman) ? nf(1).format(sc.altman) : '—', interp(sc.altman, [[0, 0], [1.81, 3.3], [2.99, 6.6], [6, 10]]), sc.altman_label,
          'Risque de défaillance : au-dessus de 3 = zone sûre, sous 1,8 = détresse.', null, sc.altman_adj),
        el('p', 'sa-note', 'Exercices ' + sc.prev_year + ' et ' + sc.year + ' · ' + sc.source + '.' + (sc.financial ? ' Attention : ces scores sont conçus pour des entreprises industrielles et commerciales et sont peu pertinents pour une banque ou un assureur.' : ''))]);
    } else {
      left = div('ov-q-left', [
        div('ov-q-empty', [el('b', '', 'Piotroski, Beneish, Altman'), el('p', '', sc.why || 'Scores indisponibles.')])]);
    }
    var cw = (o.quality_why || {}).conversion;
    var right = div('ov-q-right', [ring, el('div', 'ov-q-cap', 'Cash-flow libre / résultat net'),
      el('div', 'sa-note', ok(conv) ? 'conversion du bénéfice en cash, cumul des exercices suivis' : 'non calculable : ' + (cw || 'données absentes')), rw]);
    var others = div('ov-q-others', [
      slider('Stabilité de la marge opérationnelle', q.margin_stability, ok(q.margin_sd) ? 'écart-type ' + nf(1).format(q.margin_sd) + ' pt' : '—'),
      slider('Exercices bénéficiaires', q.years ? 10 * q.profit_years / q.years : null, q.years ? q.profit_years + ' sur ' + q.years : '—'),
      slider('Exercices à cash-flow libre positif', q.fcf_n ? 10 * q.fcf_years / q.fcf_n : null, q.fcf_n ? q.fcf_years + ' sur ' + q.fcf_n : '—'),
      slider('Avantage concurrentiel (notes de la fiche)', ok(q.moat) ? q.moat * 2 : null, ok(q.moat) ? nf(1).format(q.moat) + ' / 5' : '—')]);
    return div('sa-card ov-q', [div('sa-card-head', [el('h2', 'sa-h2', 'Qualité')]), div('ov-q-grid', [left, right]), others,
      el('p', 'sa-note', 'Curseur à droite = meilleur. Les quatre dernières mesures sont calculées sur les exercices de la fiche.')]);
  }

  // ------------------------------------------------------------------ estimations des analystes
  var GRADE = { 'strong buy': 'Achat fort', 'buy': 'Achat', 'outperform': 'Surperformance', 'overweight': 'Surpondérer', 'accumulate': 'Accumuler', 'add': 'Renforcer',
    'hold': 'Conserver', 'neutral': 'Neutre', 'equal-weight': 'Pondération neutre', 'market perform': 'En ligne avec le marché', 'sector perform': 'En ligne avec le secteur', 'peer perform': 'En ligne avec les pairs',
    'reduce': 'Alléger', 'underperform': 'Sous-performance', 'underweight': 'Sous-pondérer', 'sell': 'Vente', 'strong sell': 'Vente forte' };
  var ACT = { up: 'relèvement', down: 'abaissement', main: 'maintien', init: 'début de suivi', reit: 'réitération' };
  function gr(g) { return GRADE[String(g || '').toLowerCase()] || g || '—'; }
  function estimatesCard(o) {
    var e = o.estimates || {}, P = o.price, t = e.targets || {};
    var card = div('sa-card ov-est', [div('sa-card-head', [el('h2', 'sa-h2', 'Estimations des analystes'), e.source ? el('span', 'sa-note', e.source) : null])]);
    var top = div('ov-est-top');
    // objectif de cours
    if (ok(t.mean)) {
      var lo = Math.min(t.low || t.mean, P) * 0.92, hi = Math.max(t.high || t.mean, P) * 1.06, X = function (v) { return (v - lo) / (hi - lo) * 100; };
      var tr = div('ov-tg-track');
      if (ok(t.low) && ok(t.high)) { var rg = el('i', 'ov-tg-range'); rg.style.left = X(t.low) + '%'; rg.style.width = (X(t.high) - X(t.low)) + '%'; tr.appendChild(rg); hover(rg, 'Objectifs de cours : plus bas ' + money(t.low) + ', plus haut ' + money(t.high)); }
      var mk = el('i', 'ov-tg-mean'); mk.style.left = X(t.mean) + '%'; tr.appendChild(mk); hover(mk, 'Objectif moyen : ' + money(t.mean) + (ok(t.median) ? ' (médian ' + money(t.median) + ')' : ''));
      var pm = el('i', 'ov-tg-px'); pm.style.left = X(P) + '%'; tr.appendChild(pm); hover(pm, 'Cours actuel : ' + money(P));
      top.appendChild(div('ov-tg', [div('ov-sl-h', [el('span', 'ov-st-t', 'Objectif de cours moyen'), el('b', '', money(t.mean) + ' (' + pct(e.upside, 0, true) + ' vs cours)')]), tr,
        div('ov-st-ax', [el('span', '', 'plus bas ' + money(t.low)), el('span', '', 'plus haut ' + money(t.high))]),
        div('ov-st-key', [div('', [el('i', 'k-range'), 'fourchette des objectifs']), div('', [el('i', 'k-med'), 'objectif moyen']), div('', [el('i', 'k-now'), 'cours actuel'])])]));
    }
    // répartition des recommandations (parties d'un tout)
    var rc = e.reco;
    if (rc) {
      var parts = [['strongBuy', 'Achat fort', '#2f9e6d'], ['buy', 'Achat', '#7cc49a'], ['hold', 'Conserver', '#8a8478'], ['sell', 'Vente', '#e08a7f'], ['strongSell', 'Vente forte', '#c0453d']];
      var tot = parts.reduce(function (a, p) { return a + (rc[p[0]] || 0); }, 0);
      if (tot) {
        var sb = div('ov-reco');
        parts.forEach(function (p) { var n = rc[p[0]] || 0; if (!n) return; var seg = el('i'); seg.style.flex = n; seg.style.background = p[2]; sb.appendChild(seg); hover(seg, p[1] + ' : ' + n + ' analyste' + (n > 1 ? 's' : '')); });
        var lg = div('ov-legend ov-reco-leg');
        parts.forEach(function (p) { var sw = el('i', 'sw'); sw.style.background = p[2]; lg.appendChild(div('', [sw, p[1] + ' ' + (rc[p[0]] || 0)])); });
        top.appendChild(div('ov-reco-box', [div('ov-sl-h', [el('span', 'ov-st-t', 'Recommandations'), el('b', '', tot + ' analystes')]), sb, lg]));
      }
    }
    if (top.children.length) card.appendChild(top);
    // tableau des exercices à venir
    var ys = e.years || [];
    if (ys.length) {
      var tb = el('table', 'ov-tbl'), th = el('tr');
      ['Exercice', "Chiffre d'affaires attendu", 'Croissance', 'BPA attendu', 'Croissance', 'PER attendu', 'Analystes'].forEach(function (h) { th.appendChild(el('th', '', h)); });
      var thead = el('thead'); thead.appendChild(th); tb.appendChild(thead);
      var tbody = el('tbody');
      ys.forEach(function (y) {
        var tr2 = el('tr');
        [y.period, bigM(y.revenue) + ' ' + SA.sym() + (ok(y.revenue_low) ? ' (' + bigM(y.revenue_low) + ' – ' + bigM(y.revenue_high) + ')' : ''), pct(y.revenue_growth, 1, true),
         (ok(y.eps) ? nf(2).format(y.eps) + ' ' + SA.sym() : '—') + (ok(y.eps_low) ? ' (' + nf(2).format(y.eps_low) + ' – ' + nf(2).format(y.eps_high) + ')' : ''), pct(y.eps_growth, 1, true), x(y.pe), ok(y.n) ? nf(0).format(y.n) : '—']
          .forEach(function (v) { tr2.appendChild(el('td', '', v)); });
        tbody.appendChild(tr2);
      });
      tb.appendChild(tbody);
      card.appendChild(div('ov-tbl-wrap', [tb]));
    }
    // derniers changements d'avis (Yahoo)
    if ((e.changes || []).length) {
      var lst = div('ov-changes', [el('div', 'ov-st-t', 'Derniers changements d’avis')]);
      e.changes.forEach(function (c) {
        lst.appendChild(div('ov-ch', [el('span', 'ov-ch-d', frDate(c.date)), el('b', '', c.firm),
          el('span', '', (ACT[c.action] || c.action) + ' : ' + (c.from && c.from !== c.to ? gr(c.from) + ' → ' : '') + gr(c.to) + (ok(c.target) ? ' · objectif ' + money(c.target) : ''))]));
      });
      card.appendChild(lst);
    }
    // avis publiés, rassemblés par l'agent
    var pub = e.published || [];
    var pb = div('ov-pub', [el('div', 'ov-st-t', 'Avis publiés, avec leurs arguments')]);
    if (pub.length) {
      pub.forEach(function (a) {
        var head = div('ov-pub-h', [el('span', 'ov-ch-d', frDate(a.date)), el('b', '', a.source), a.type ? el('span', 'sa-chip', a.type) : null,
          el('span', '', (a.view || '') + (a.target_txt ? ' · objectif ' + (ok(a.target) ? money(a.target) : a.target_txt) : ''))]);
        var why = el('p', 'ov-pub-w', a.why || '');
        if (a.url) { var lk = el('a', '', 'source'); lk.href = a.url; lk.target = '_blank'; lk.rel = 'noopener noreferrer'; why.appendChild(document.createTextNode(' ')); why.appendChild(lk); }
        pb.appendChild(div('ov-pub-i', [head, why]));
      });
    } else {
      pb.appendChild(el('p', 'sa-note', 'Aucun avis enregistré pour l\u2019instant.'));
    }
    var go = el('button', 'sa-btn sa-btn-main', pub.length ? '⟳ Mettre à jour les avis publiés (agent)' : 'Chercher les avis publiés (agent)'); go.type = 'button';
    go.onclick = function () { window.SAJob && window.SAJob('estimations', 'Avis des analystes', 'L\u2019agent cherche les estimations et les arguments publiés sur internet… (souvent 3 à 10 minutes avec un modèle local)'); };
    pb.appendChild(div('ov-actions', [go, el('span', 'sa-note', 'Lance la commande /estimations-action de l\u2019agent OpenClaw et affiche sa réponse ici.')]));
    card.appendChild(pb);
    if (!e.source && !pub.length && !(e.years || []).length) card.insertBefore(el('p', 'sa-note', 'Cliquez sur « Actualiser » pour relever le consensus des analystes sur Yahoo Finance.'), card.children[1]);
    card.appendChild(el('p', 'sa-note', 'Ce sont des prévisions et des avis de tiers, souvent faux à un ou deux ans : ils montrent ce que le marché attend, pas ce qui va se passer.'));
    return card;
  }
  function frDate(sv) { if (!sv) return '—'; var M = ['janv.', 'févr.', 'mars', 'avr.', 'mai', 'juin', 'juil.', 'août', 'sept.', 'oct.', 'nov.', 'déc.'], q = String(sv).slice(0, 10).split('-'); return (+q[2]) + ' ' + M[+q[1] - 1] + ' ' + q[0]; }

  // ------------------------------------------------------------------ juste valeur
  function fair(o) {
    var f = o.fair || {}, P = o.price;
    var card = div('sa-card ov-fair', [div('sa-card-head', [el('h2', 'sa-h2', 'Estimation de la juste valeur')])]);
    if (!ok(f.base)) { card.appendChild(el('p', 'sa-note', 'Pas de scénario de valorisation dans la fiche.')); return card; }
    var gap = f.gap, tag = gap > 20 ? 'surévaluée' : gap < -20 ? 'sous-évaluée' : gap > 0 ? 'légèrement au-dessus' : 'légèrement en dessous';
    card.firstChild.appendChild(el('span', 'sa-chip ' + (gap > 20 ? 'sa-chip-bad' : gap < -20 ? 'sa-chip-good' : ''), (gap > 0 ? '+' : '') + nf(0).format(gap) + ' % · ' + tag));
    // échelle : de 0,5 à 1,9 fois la juste valeur, bornée par les scénarios et le cours
    var lo = Math.min(f.base * 0.55, ok(f.bear) ? f.bear * 0.95 : Infinity, P * 0.9), hi = Math.max(f.base * 1.6, ok(f.bull) ? f.bull * 1.05 : 0, P * 1.1);
    var X = function (v) { return (v - lo) / (hi - lo) * 100; };
    var zone = div('ov-zones', [el('i', 'z-g'), el('i', 'z-y'), el('i', 'z-r')]);
    zone.children[0].style.width = X(f.base * 0.8) + '%';
    zone.children[1].style.left = X(f.base * 0.8) + '%'; zone.children[1].style.width = (X(f.base * 1.2) - X(f.base * 0.8)) + '%';
    zone.children[2].style.left = X(f.base * 1.2) + '%'; zone.children[2].style.width = (100 - X(f.base * 1.2)) + '%';
    function mark(v, cls, label, sub) {
      var m = div('ov-fmark ' + cls, [el('b', '', label), el('span', '', sub)]); m.style.left = X(v) + '%'; hover(m, label + ' : ' + money(v)); return m;
    }
    var scale = div('ov-fscale', [zone, mark(f.base, 'fv', money(f.base), 'juste valeur (central)'), mark(P, 'px', money(P), 'cours actuel')]);
    if (ok(f.bear)) scale.appendChild(mark(f.bear, 'sc', '', ''));
    if (ok(f.bull)) scale.appendChild(mark(f.bull, 'sc', '', ''));
    card.appendChild(div('ov-zl', [el('span', 'g', '20 % sous la juste valeur'), el('span', 'y', 'Prix correct'), el('span', 'r', '20 % au-dessus')]));
    card.appendChild(scale);
    card.appendChild(el('p', 'sa-note', 'Fourchette des scénarios : pessimiste ' + money(f.bear) + ' · central ' + money(f.base) + ' · optimiste ' + money(f.bull) + ' (petits traits). C’est une estimation qui dépend des hypothèses ci-dessous, pas un objectif de cours.'));
    card.appendChild(div('ov-tiles ov-tiles-3', [tile(pct(f.rev_growth), "Croissance du CA par an (5 ans)", 'c-p'), tile(pct(f.wacc), "Taux d'actualisation", 'c-d'), tile(pct(f.terminal_g), 'Croissance à long terme', 'c-h')]));
    return card;
  }

  // ------------------------------------------------------------------ valorisation : bandes historiques
  function strip(label, now, med, mn, mxv, n) {
    var box = div('ov-strip', [div('ov-sl-h', [el('span', 'ov-st-t', label), el('b', '', ok(now) ? 'actuel ' + x(now) : 'actuel : non calculable (perte ou cash-flow négatif)')])]);
    var vals = [now, med, mn, mxv].filter(ok);
    if (!vals.length) { box.appendChild(el('p', 'sa-note', 'Non calculable (bénéfice ou cash-flow négatif).')); return box; }
    var top = Math.max.apply(null, vals) * 1.15, X = function (v) { return Math.max(0, Math.min(100, v / top * 100)); };
    var tr = div('ov-st-track');
    if (ok(mn) && ok(mxv)) { var rg = el('i', 'ov-st-range'); rg.style.left = X(mn) + '%'; rg.style.width = (X(mxv) - X(mn)) + '%'; tr.appendChild(rg); hover(rg, 'Plus bas et plus haut sur ' + n + ' exercices : ' + x(mn) + ' – ' + x(mxv)); }
    if (ok(med)) { var md = el('i', 'ov-st-med'); md.style.left = X(med) + '%'; tr.appendChild(md); hover(md, 'Médiane sur ' + n + ' exercices : ' + x(med)); }
    if (ok(now)) { var dt = el('i', 'ov-st-now ' + (ok(med) && now > med ? 'hi' : 'lo')); dt.style.left = X(now) + '%'; tr.appendChild(dt); hover(dt, 'Actuel : ' + x(now)); }
    box.appendChild(tr);
    var ax = div('ov-st-ax', [el('span', '', '0x'), el('span', '', x(top))]);
    box.appendChild(ax);
    var diff = ok(now) && ok(med) ? 100 * (now / med - 1) : null;
    box.appendChild(el('div', 'ov-st-leg', 'Médiane ' + n + ' exercices : ' + x(med) + (diff !== null ? ' · actuel ' + (diff >= 0 ? nf(0).format(diff) + ' % au-dessus' : nf(0).format(-diff) + ' % en dessous') : '')));
    return box;
  }
  function value(o) {
    var v = o.value || {};
    var head = div('sa-card-head', [el('h2', 'sa-h2', 'Valorisation'), div('ov-chips', [el('span', 'sa-chip', 'PER prévisionnel ' + x(v.fwd_pe)), el('span', 'sa-chip', 'PEG ' + (ok(v.peg) ? nf(2).format(v.peg) : '—'))])]);
    return div('sa-card ov-val', [head,
      strip('PER (cours / bénéfice)', v.pe, v.pe_med, v.pe_min, v.pe_max, v.n),
      strip('P/FCF (cours / cash-flow libre)', v.pfcf, v.pfcf_med, v.pfcf_min, v.pfcf_max, v.n),
      div('ov-st-key', [div('', [el('i', 'k-range'), 'plus bas – plus haut historique']), div('', [el('i', 'k-med'), 'médiane']), div('', [el('i', 'k-now'), 'actuel'])]),
      el('p', 'sa-note', 'Plus l’actuel est à droite de la médiane, plus l’action est chère par rapport à sa propre histoire. PEG = PER / croissance annuelle du BPA ; autour de 1 ou moins, la croissance « paie » le PER.')]);
  }

  dash.draw('overview', function (box) {
    var o = (SA.mine('overview') || [])[0], co = SA.company();
    if (!o) { box.replaceChildren(el('p', 'sa-note', 'Vue d’ensemble indisponible pour cette valeur (fiche incomplète).')); return; }
    box.replaceChildren(
      hero(o, co),
      div('sa-grid ov-grid', [keyStats(o), div('ov-col', [results(o), quality(o)])]),
      div('sa-grid ov-grid', [fair(o), value(o)]),
      estimatesCard(o),
      el('p', 'sa-note ov-foot', 'Données : ' + (co.as_of || '') + ' · cours ' + money(o.price) + ' (' + o.price_date + '). Notes calculées par des barèmes fixes, détaillés à la fin de chaque rapport. Ce tableau n’est pas un conseil en investissement.'));
  });
})();
