/* Onglet « Récap » : chaque donnée expliquée, lecture par horizon, projections, risque, conclusion rédigée par l'IA.
   Données : data/recap.json (tools/recap.py) — règles fixes, pas de recommandation. */
(function () {
  var SA = window.SA, NS = 'http://www.w3.org/2000/svg', el = SA.el;
  var nf = function (d) { return new Intl.NumberFormat('fr-FR', { minimumFractionDigits: d, maximumFractionDigits: d }); };
  function ok(v) { return v !== null && v !== undefined && v !== '' && !isNaN(+v); }
  function money(v) { return ok(v) ? nf(v >= 1000 ? 0 : 2).format(v) + ' ' + SA.sym() : '—'; }
  function pct(v, s) { return ok(v) ? (s && v > 0 ? '+' : '') + nf(1).format(v) + ' %' : '—'; }
  function div(cls, kids) { var d = el('div', cls); (kids || []).forEach(function (k) { if (k) d.appendChild(typeof k === 'string' ? document.createTextNode(k) : k); }); return d; }
  function svg(tag, a) { var e = document.createElementNS(NS, tag); for (var k in a) e.setAttribute(k, a[k]); return e; }
  var VCLS = { 'positif': 'good', 'neutre': 'mid', 'négatif': 'bad', 'inconnu': 'unk' };
  var VTXT = { 'positif': 'Positif', 'neutre': 'Neutre', 'négatif': 'Négatif', 'inconnu': 'Non disponible' };
  function tone(score) { return !ok(score) ? 'unk' : score >= 6 ? 'good' : score >= 4.5 ? 'mid' : 'bad'; }

  function head(r, co) {
    var g = div('rc-score', [el('div', 'rc-big', ok(r.score10) ? nf(1).format(r.score10) : '—'), el('div', 'rc-of', 'sur 10'),
      el('div', 'rc-alt', ok(r.score20) ? '= ' + nf(1).format(r.score20) + ' sur 20' : ''), el('div', 'rc-cap', 'Note globale')]);
    var hz = div('rc-hz', r.horizons.map(function (h) {
      return div('rc-h ' + tone(h.score), [el('div', 'rc-h-n', h.name), div('rc-h-v', [el('b', '', ok(h.score) ? nf(1).format(h.score) : '—'), el('span', '', '/10')]),
        el('div', 'rc-h-l', h.label), el('div', 'rc-h-b', 'D’après : ' + h.based_on + '.')]);
    }));
    var c = r.count || {};
    var bal = div('rc-bal', [el('span', 'ov-adj good', c.pos + ' positifs'), el('span', 'ov-adj mid', c.neu + ' neutres'), el('span', 'ov-adj bad', c.neg + ' négatifs'),
      c.unk ? el('span', 'ov-adj unk', c.unk + ' non disponibles') : null]);
    var sw = div('rc-sw', [
      div('', [el('b', '', 'Points forts : '), document.createTextNode((r.strengths || []).join(', ') || '—')]),
      div('', [el('b', '', 'Points faibles : '), document.createTextNode((r.weaknesses || []).join(', ') || '—')])]);
    return div('sa-card rc-head', [div('rc-head-g', [g, div('', [el('h2', 'sa-h2', 'Conclusion des chiffres'), bal, hz, sw])]),
      el('p', 'sa-note', 'Notes calculées par des règles fixes à partir de toutes les données du dashboard (détail plus bas). Une note élevée veut dire que les chiffres sont bons à cet horizon selon ces critères ; ce n’est pas une recommandation d’achat. Avis de la fiche : ' + (r.verdict || '—') + (r.verdict_line ? ' — ' + r.verdict_line : '') + '.')]);
  }

  // ---------------------------------------------- projection : historique + éventail des scénarios (un seul axe)
  function fan(r) {
    var pr = r.projection || {}, rows = pr.rows || [];
    var px = (SA.mine('prices') || []).map(function (x) { return { t: Date.parse(x.date), v: +x.close }; }).filter(function (x) { return x.v > 0; }).sort(function (a, b) { return a.t - b.t; });
    if (!rows.length || !px.length) return null;
    var last = px[px.length - 1], start = last.t - 5 * 365.25 * 864e5;
    var hist = px.filter(function (x) { return x.t >= start; });
    var fut = function (k) { return [{ t: last.t, v: last.v }].concat(rows.filter(function (rw) { return rw[k]; }).map(function (rw) { return { t: last.t + rw.horizon * 365.25 * 864e5, v: rw[k].price }; })); };
    var B = fut('bear'), M = fut('base'), U = fut('bull');
    var all = hist.concat(B, M, U).map(function (p) { return p.v; });
    var W = 640, H = 260, ml = 54, mr = 112, mt = 14, mb = 28;
    var t0 = hist[0].t, t1 = U[U.length - 1].t, lo = 0, hi = Math.max.apply(null, all) * 1.08;
    var X = function (t) { return ml + (t - t0) / (t1 - t0) * (W - ml - mr); }, Y = function (v) { return mt + (hi - v) / (hi - lo) * (H - mt - mb); };
    var s = svg('svg', { viewBox: '0 0 ' + W + ' ' + H, class: 'rc-fan', role: 'img', 'aria-label': 'Cours sur 5 ans et projections à 1, 3 et 5 ans' });
    var step = Math.pow(10, Math.floor(Math.log10(hi / 4))); if (hi / step > 8) step *= 2; if (hi / step > 8) step *= 2.5;
    for (var v = 0; v <= hi; v += step) {
      s.appendChild(svg('line', { x1: ml, x2: W - mr, y1: Y(v), y2: Y(v), stroke: 'rgba(255,255,255,.07)' }));
      var tx = svg('text', { x: ml - 6, y: Y(v) + 4, 'text-anchor': 'end', class: 'ov-ax' }); tx.textContent = nf(0).format(v); s.appendChild(tx);
    }
    var y0 = new Date(t0).getFullYear(), y1 = new Date(t1).getFullYear();
    for (var y = y0 + 1; y <= y1; y++) {
      var tt = Date.parse(y + '-01-01'); if (tt < t0 || tt > t1) continue;
      var lx = svg('text', { x: X(tt), y: H - 8, 'text-anchor': 'middle', class: 'ov-ax' }); lx.textContent = y; s.appendChild(lx);
    }
    s.appendChild(svg('line', { x1: X(last.t), x2: X(last.t), y1: mt, y2: H - mb, stroke: 'rgba(255,255,255,.25)' }));
    var band = U.map(function (p) { return X(p.t) + ',' + Y(p.v); }).concat(B.slice().reverse().map(function (p) { return X(p.t) + ',' + Y(p.v); }));
    s.appendChild(svg('polygon', { points: band.join(' '), fill: 'var(--sa-gold)', 'fill-opacity': .12 }));
    var path = function (pts) { return pts.map(function (p, i) { return (i ? 'L' : 'M') + X(p.t).toFixed(1) + ',' + Y(p.v).toFixed(1); }).join(''); };
    s.appendChild(svg('path', { d: path(hist), fill: 'none', stroke: '#c9c2b6', 'stroke-width': 2, 'stroke-linejoin': 'round' }));
    [[B, 1], [U, 1], [M, 2.5]].forEach(function (a) { s.appendChild(svg('path', { d: path(a[0]), fill: 'none', stroke: 'var(--sa-gold)', 'stroke-width': a[1], 'stroke-linejoin': 'round', 'stroke-opacity': a[1] > 2 ? 1 : .7 })); });
    [['Optimiste', U], ['Central', M], ['Pessimiste', B]].forEach(function (a, i) {
      var p = a[1][a[1].length - 1];
      s.appendChild(svg('circle', { cx: X(p.t), cy: Y(p.v), r: 4, fill: 'var(--sa-gold)', stroke: '#1c1813', 'stroke-width': 2 }));
      var tl = svg('text', { x: X(p.t) + 8, y: Y(p.v) + 4 + (i === 0 ? -4 : i === 2 ? 6 : 0), class: 'ov-ax rc-fan-l' }); tl.textContent = a[0] + ' ' + money(p.v); s.appendChild(tl);
    });
    var nowl = svg('text', { x: X(last.t) - 4, y: mt + 10, 'text-anchor': 'end', class: 'ov-ax' }); nowl.textContent = 'aujourd’hui ' + money(last.v); s.appendChild(nowl);
    return s;
  }

  function projection(r) {
    var pr = r.projection || {}, rows = pr.rows || [];
    var card = div('sa-card rc-proj', [div('sa-card-head', [el('h2', 'sa-h2', 'Projection du cours'), el('span', 'sa-chip', 'scénarios, pas des prévisions')])]);
    if (!rows.length) { card.appendChild(el('p', 'sa-note', 'Projection impossible : il manque un bénéfice positif ou un scénario de valorisation.')); return card; }
    var f = fan(r); if (f) card.appendChild(f);
    var lg = div('ov-legend', [div('', [el('i', 'sw rc-sw-h'), 'Cours des 5 dernières années']), div('', [el('i', 'sw rc-sw-m'), 'Scénario central']), div('', [el('i', 'sw rc-sw-b'), 'Entre pessimiste et optimiste'])]);
    card.appendChild(lg);
    var tb = el('table', 'ov-tbl rc-tbl'), thead = el('thead'), tr = el('tr');
    ['Horizon', 'Pessimiste', 'Central', 'Optimiste'].forEach(function (h) { tr.appendChild(el('th', '', h)); });
    thead.appendChild(tr); tb.appendChild(thead);
    var tbody = el('tbody');
    rows.forEach(function (rw) {
      var t2 = el('tr'); t2.appendChild(el('td', '', rw.horizon + (rw.horizon > 1 ? ' ans' : ' an')));
      ['bear', 'base', 'bull'].forEach(function (k) {
        var c = rw[k], td = el('td');
        if (c) { td.appendChild(el('b', '', money(c.price))); td.appendChild(el('div', 'rc-ret ' + (c.total_pct >= 0 ? 'pos' : 'neg'), pct(c.total_pct, true) + (rw.horizon > 1 ? ' (' + pct(c.annual_pct, true) + '/an)' : ''))); }
        else td.textContent = '—';
        t2.appendChild(td);
      });
      tbody.appendChild(t2);
    });
    tb.appendChild(tbody); card.appendChild(div('ov-tbl-wrap', [tb]));
    if (pr.analysts) {
      var an = pr.analysts, ab = div('rc-an', [el('b', '', 'Objectifs des analystes à 1 an : '),
        document.createTextNode('plus bas ' + money(an.low) + ' · moyen ' + money(an.mean) + ' (' + pct(an.upside, true) + ') · plus haut ' + money(an.high) + '.')]);
      if (an.note) ab.appendChild(el('div', 'rc-an-n', an.note));
      ab.appendChild(el('div', 'sa-note', 'Source : ' + (an.source || 'Yahoo Finance') + '. Affichés à part : ils ne servent pas aux scénarios ci-dessus.'));
      card.appendChild(ab);
    }
    var p1 = pr.per_1000 || {};
    card.appendChild(div('rc-1000', [el('span', 'rc-1000-t', '1 000 € investis aujourd’hui, dans 5 ans :'),
      el('span', 'ov-adj bad', 'pessimiste ' + (ok(p1.bear) ? nf(0).format(p1.bear) + ' €' : '—')),
      el('span', 'ov-adj mid', 'central ' + (ok(p1.base) ? nf(0).format(p1.base) + ' €' : '—')),
      el('span', 'ov-adj good', 'optimiste ' + (ok(p1.bull) ? nf(0).format(p1.bull) + ' €' : '—'))]));
    var ul = el('ul', 'rc-hyp'); (pr.assumptions || []).forEach(function (a) { ul.appendChild(el('li', '', a)); });
    card.appendChild(el('div', 'ov-st-t', 'Sur quoi reposent ces chiffres'));
    card.appendChild(ul);
    card.appendChild(el('p', 'sa-note', 'Gains dividendes compris, avant impôts et frais. Le cours réel peut sortir de la fourchette : elle décrit des hypothèses raisonnables, pas des limites.'));
    return card;
  }

  function risk(r) {
    var k = r.risk || {};
    var lv = { 'Faible': 'good', 'Moyen': 'mid', 'Élevé': 'bad', 'Très élevé': 'bad' }[k.level] || 'unk';
    var rows = [
      ['Volatilité', ok(k.vol) ? nf(0).format(k.vol) + ' % par an' : '—', 'Ampleur habituelle des variations sur un an (5 dernières années). Au-dessus de 30 %, le cours bouge beaucoup.'],
      ['Pire baisse passée', ok(k.max_dd) ? nf(0).format(k.max_dd) + ' %' : '—', ok(k.max_dd) ? 'Du plus haut au plus bas, entre ' + k.dd_from + ' et ' + k.dd_to + ' (sur ' + nf(0).format(k.years) + ' ans d’historique).' : ''],
      ['Pire année (12 mois glissants)', ok(k.worst12) ? nf(0).format(k.worst12) + ' %' : '—', 'La plus forte baisse constatée sur 12 mois consécutifs.'],
      ['Mauvaise année « 1 sur 20 »', ok(k.bad_year) ? nf(0).format(k.bad_year) + ' %' : '—', 'Ordre de grandeur tiré de la volatilité : une baisse de cette taille sur un an n’a rien d’exceptionnel pour ce titre.']];
    var card = div('sa-card rc-risk', [div('sa-card-head', [el('h2', 'sa-h2', 'Le risque'), el('span', 'ov-adj ' + lv, 'Risque ' + (k.level || '—').toLowerCase())])]);
    rows.forEach(function (x) { card.appendChild(div('rc-rk', [div('ov-sl-h', [el('span', 'ov-sn', x[0]), el('b', '', x[1])]), el('div', 'ov-sr-l', x[2])])); });
    if ((k.flags || []).length) card.appendChild(el('p', 'rc-flags', 'Signaux qui alourdissent le risque : ' + k.flags.join(', ') + '.'));
    card.appendChild(el('p', 'sa-note', 'N’investissez que de l’argent dont vous n’aurez pas besoin pendant la durée visée, et répartissez-le sur plusieurs actions.'));
    return card;
  }

  function aiCard(r) {
    var card = div('sa-card rc-ai', [div('sa-card-head', [el('h2', 'sa-h2', 'Conclusion rédigée')])]);
    if (r.ai && r.ai.text) card.appendChild(window.SAmd ? window.SAmd(r.ai.text) : el('p', '', r.ai.text));
    else card.appendChild(el('p', 'sa-note', 'Pas encore de conclusion rédigée pour cette action.'));
    var b1 = el('button', 'sa-btn', 'Rédiger avec l’IA locale (1 à 3 min)'); b1.type = 'button';
    b1.onclick = function () { window.SAJob && window.SAJob('conclusion_ia', 'Conclusion par l’IA locale', 'Le modèle local rédige la conclusion à partir des chiffres du dashboard…'); };
    var b2 = el('button', 'sa-btn sa-btn-main', 'Analyse approfondie par l’agent (internet, 5 à 15 min)'); b2.type = 'button';
    b2.onclick = function () { window.SAJob && window.SAJob('conclusion', 'Conclusion par l’agent', 'L’agent vérifie les dernières nouvelles sur internet et rédige la conclusion…'); };
    card.appendChild(div('ov-actions', [b1, b2]));
    card.appendChild(el('p', 'sa-note', 'L’IA locale n’utilise que les chiffres ci-dessous. L’agent ajoute les nouvelles récentes trouvées sur internet (commande /conclusion-action). Une IA peut se tromper : les tableaux font foi.'));
    return card;
  }

  function details(r) {
    var card = div('sa-card rc-det', [div('sa-card-head', [el('h2', 'sa-h2', 'Toutes les données, une par une')])]);
    r.sections.forEach(function (sec) {
      var g = div('rc-sec', [el('h3', 'rc-sec-t', sec.title)]);
      sec.items.forEach(function (it) {
        g.appendChild(div('rc-it', [
          div('rc-it-h', [el('span', 'rc-it-n', it.name), el('b', 'rc-it-v', it.value), el('span', 'ov-adj ' + VCLS[it.verdict], VTXT[it.verdict])]),
          el('div', 'rc-it-w', it.what), el('div', 'rc-it-y', it.why)]));
      });
      card.appendChild(g);
    });
    return card;
  }

  dash.draw('recap', function (box) {
    var r = (SA.mine('recap') || [])[0], co = SA.company();
    if (!r) { box.replaceChildren(el('p', 'sa-note', 'Récap indisponible pour cette valeur.')); return; }
    box.replaceChildren(head(r, co), div('sa-grid ov-grid', [projection(r), div('ov-col', [risk(r), aiCard(r)])]), details(r),
      el('p', 'sa-note ov-foot', 'Ce récapitulatif applique des règles fixes aux données du dashboard. Il ne constitue pas un conseil en investissement : les projections sont des scénarios et le passé ne préjuge pas de l’avenir.'));
  });
})();
