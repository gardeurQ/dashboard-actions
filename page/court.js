/* Onglet « Court terme » : cours quotidiens, moyennes mobiles, RSI 14 jours, niveaux (supports, résistances, retracements)
   avec le PER à chaque niveau. Données : data/court_terme.json (tools/shortterm.py). Des repères, pas des prévisions. */
(function () {
  var SA = window.SA, el = SA.el;
  var C = { fg: '#f4f1ea', mut: '#b0a798', m20: '#4d9bff', m50: '#e8b04a', m200: '#a78bfa', sup: '#3ecf8e', res: '#ff5a4f', grid: 'rgba(255,255,255,.08)' };
  var nf = function (d) { return new Intl.NumberFormat('fr-FR', { minimumFractionDigits: d, maximumFractionDigits: d }); };
  function ok(v) { return v !== null && v !== undefined && v !== '' && !isNaN(+v); }
  function money(v) { return ok(v) ? nf(v >= 1000 ? 0 : 2).format(v) + ' ' + SA.sym() : '—'; }
  function pct(v, s) { return ok(v) ? (s !== false && v > 0 ? '+' : '') + nf(1).format(v) + ' %' : '—'; }
  function frd(s) { return s ? s.slice(8, 10) + '/' + s.slice(5, 7) + '/' + s.slice(0, 4) : '—'; }
  function div(cls, kids) { var d = el('div', cls); (kids || []).forEach(function (k) { if (k) d.appendChild(typeof k === 'string' ? document.createTextNode(k) : k); }); return d; }
  function tile(v, label, sub) { return div('ov-tile', [el('div', 'ov-tv', v), el('div', 'ov-tl', label), sub ? el('div', 'ct-sub', sub) : null]); }
  var span = 126;   // séances affichées (6 mois par défaut)

  function chart(box, r) {
    var all = r.chart || [], rows = all.slice(-span);
    if (rows.length < 10) { box.replaceChildren(el('p', 'sa-note', 'Pas assez de cours quotidiens.')); return; }
    var D = function (s) { return new Date(s + 'T00:00:00Z'); };
    var W = Math.max(280, box.clientWidth || 640), H = 330, m = { t: 12, r: 64, b: 26, l: 52 };
    box.replaceChildren();
    var svg = d3.select(box).append('svg').attr('class', 'sa-svg').attr('width', W).attr('height', H).attr('viewBox', '0 0 ' + W + ' ' + H)
      .attr('role', 'img').attr('aria-label', 'Cours quotidien et moyennes mobiles');
    var lv = (r.supports || []).slice(0, 2).map(function (x, i) { return { p: x.price, t: 'S' + (i + 1), c: C.sup }; })
      .concat((r.resistances || []).slice(0, 2).map(function (x, i) { return { p: x.price, t: 'R' + (i + 1), c: C.res }; }));
    var vals = []; rows.forEach(function (x) { ['close', 'm20', 'm50', 'm200'].forEach(function (k) { if (ok(x[k])) vals.push(+x[k]); }); });
    var lo = d3.min(vals), hi = d3.max(vals);
    lv = lv.filter(function (l) { return l.p > lo * 0.85 && l.p < hi * 1.15; });
    lv.forEach(function (l) { lo = Math.min(lo, l.p); hi = Math.max(hi, l.p); });
    var pad = (hi - lo) * 0.06;
    var x = d3.scaleUtc().domain([D(rows[0].date), D(rows[rows.length - 1].date)]).range([m.l, W - m.r]);
    var y = d3.scaleLinear().domain([lo - pad, hi + pad]).nice().range([H - m.b, m.t]);
    var g = svg.append('g').attr('class', 'sa-axis');
    g.append('g').attr('transform', 'translate(0,' + (H - m.b) + ')').call(d3.axisBottom(x).ticks(Math.max(3, Math.floor((W - m.l - m.r) / 90))).tickFormat(d3.utcFormat(span > 200 ? '%m/%Y' : '%d/%m')).tickSize(0).tickPadding(8)).call(function (s) { s.select('.domain').remove(); });
    g.append('g').attr('transform', 'translate(' + m.l + ',0)').call(d3.axisLeft(y).ticks(5).tickSize(-(W - m.l - m.r)).tickPadding(6).tickFormat(function (v) { return nf(v >= 1000 ? 0 : v >= 100 ? 0 : 2).format(v); })).call(function (s) { s.select('.domain').remove(); });
    lv.forEach(function (l) {
      svg.append('line').attr('x1', m.l).attr('x2', W - m.r).attr('y1', y(l.p)).attr('y2', y(l.p)).style('stroke', l.c).attr('stroke-dasharray', '4 4').attr('stroke-width', 1).style('opacity', .7);
      var tg = svg.append('g').attr('transform', 'translate(' + (W - m.r + 6) + ',' + y(l.p) + ')');
      tg.append('rect').attr('x', 0).attr('y', -8).attr('width', 54).attr('height', 16).attr('rx', 5).style('fill', l.c).style('opacity', .2);
      tg.append('text').attr('x', 27).attr('y', 4).attr('text-anchor', 'middle').style('fill', l.c).style('font-size', '11px').style('font-weight', 700).text(l.t + ' ' + nf(l.p >= 100 ? 0 : 2).format(l.p));
    });
    var path = function (k, col, w, dash) {
      var pts = rows.filter(function (q) { return ok(q[k]); });
      svg.append('path').attr('fill', 'none').style('stroke', col).attr('stroke-width', w).attr('stroke-dasharray', dash || null)
        .attr('d', d3.line().x(function (q) { return x(D(q.date)); }).y(function (q) { return y(+q[k]); })(pts));
    };
    path('m200', C.m200, 1.5); path('m50', C.m50, 1.5); path('m20', C.m20, 1.5, '4 3'); path('close', C.fg, 2);
    // infobulle
    var tip = el('div', 'sa-tip'); tip.hidden = true; box.style.position = 'relative'; box.appendChild(tip);
    var rule = svg.append('line').attr('y1', m.t).attr('y2', H - m.b).style('stroke', 'rgba(255,255,255,.35)').attr('stroke-dasharray', '3 3').style('display', 'none');
    var dot = svg.append('circle').attr('r', 4).style('fill', C.fg).style('stroke', '#12100c').attr('stroke-width', 2).style('display', 'none');
    var bis = d3.bisector(function (q) { return D(q.date); }).center;
    svg.append('rect').attr('x', m.l).attr('y', m.t).attr('width', W - m.l - m.r).attr('height', H - m.t - m.b).attr('fill', 'transparent')
      .on('pointermove', function (ev) {
        var q = rows[bis(rows, x.invert(d3.pointer(ev)[0]))]; if (!q) return;
        var cx = x(D(q.date));
        rule.attr('x1', cx).attr('x2', cx).style('display', null); dot.attr('cx', cx).attr('cy', y(+q.close)).style('display', null);
        tip.replaceChildren(el('div', 'sa-tip-h', frd(q.date)), el('div', '', 'Cours : ' + money(q.close)));
        [['Moyenne 20 j', 'm20'], ['Moyenne 50 j', 'm50'], ['Moyenne 200 j', 'm200']].forEach(function (a) { if (ok(q[a[1]])) tip.appendChild(el('div', '', a[0] + ' : ' + money(q[a[1]]))); });
        if (ok(q.rsi)) tip.appendChild(el('div', '', 'RSI 14 j : ' + nf(0).format(q.rsi)));
        tip.hidden = false;
        var tw = tip.offsetWidth; tip.style.left = Math.min(W - tw - 4, Math.max(4, cx + (cx > W / 2 ? -tw - 12 : 12))) + 'px'; tip.style.top = m.t + 4 + 'px';
      })
      .on('pointerleave', function () { tip.hidden = true; rule.style('display', 'none'); dot.style('display', 'none'); });
  }

  function rsiChart(box, r) {
    var rows = (r.chart || []).slice(-span).filter(function (q) { return ok(q.rsi); });
    if (rows.length < 10) { box.replaceChildren(); return; }
    var D = function (s) { return new Date(s + 'T00:00:00Z'); };
    var W = Math.max(280, box.clientWidth || 640), H = 120, m = { t: 8, r: 64, b: 20, l: 52 };
    box.replaceChildren();
    var svg = d3.select(box).append('svg').attr('class', 'sa-svg').attr('width', W).attr('height', H).attr('viewBox', '0 0 ' + W + ' ' + H).attr('role', 'img').attr('aria-label', 'RSI 14 jours');
    var x = d3.scaleUtc().domain([D(rows[0].date), D(rows[rows.length - 1].date)]).range([m.l, W - m.r]);
    var y = d3.scaleLinear().domain([0, 100]).range([H - m.b, m.t]);
    svg.append('rect').attr('x', m.l).attr('width', W - m.l - m.r).attr('y', y(70)).attr('height', y(30) - y(70)).style('fill', 'rgba(255,255,255,.04)');
    [30, 70].forEach(function (v) {
      svg.append('line').attr('x1', m.l).attr('x2', W - m.r).attr('y1', y(v)).attr('y2', y(v)).style('stroke', C.grid).attr('stroke-width', 1);
      svg.append('text').attr('x', m.l - 6).attr('y', y(v) + 4).attr('text-anchor', 'end').style('fill', C.mut).style('font-size', '11px').text(v);
    });
    svg.append('text').attr('x', W - m.r + 6).attr('y', y(85)).style('fill', C.mut).style('font-size', '11px').text('surachat');
    svg.append('text').attr('x', W - m.r + 6).attr('y', y(12)).style('fill', C.mut).style('font-size', '11px').text('survente');
    svg.append('path').attr('fill', 'none').style('stroke', C.m20).attr('stroke-width', 2)
      .attr('d', d3.line().x(function (q) { return x(D(q.date)); }).y(function (q) { return y(+q.rsi); })(rows));
  }

  function levelsTable(r) {
    var rows = [];
    (r.resistances || []).slice().reverse().forEach(function (x, i, a) { rows.push(['R' + (a.length - i), 'Résistance', x]); });
    rows.push(['', 'Cours actuel', { price: r.last, dist: 0, pe: r.pe_now, why: 'dernier cours (' + frd(r.date) + ')' }]);
    (r.supports || []).forEach(function (x, i) { rows.push(['S' + (i + 1), 'Support', x]); });
    var t = el('table', 'sa-table ct-table ct-lv');
    var th = el('thead'); var tr = el('tr'); ['', 'Niveau', 'Prix', 'Écart', 'PER à ce prix', 'Pourquoi ce niveau'].forEach(function (h) { tr.appendChild(el('th', '', h)); }); th.appendChild(tr); t.appendChild(th);
    var tb = el('tbody');
    rows.forEach(function (rw) {
      var x = rw[2], tr = el('tr', rw[1] === 'Cours actuel' ? 'ct-now' : '');
      var tag = el('span', 'ct-tag ' + (rw[1] === 'Support' ? 'sup' : rw[1] === 'Résistance' ? 'res' : ''), rw[0]);
      [tag, rw[1], money(x.price), rw[1] === 'Cours actuel' ? '—' : pct(x.dist), ok(x.pe) ? nf(1).format(x.pe) : '—', x.why].forEach(function (v) { var td = el('td'); if (typeof v === 'string') td.textContent = v; else td.appendChild(v); tr.appendChild(td); });
      tb.appendChild(tr);
    });
    t.appendChild(tb);
    return div('sa-scroll', [t]);
  }

  function fibTable(r) {
    var mv = r.move; if (!mv) return el('p', 'sa-note', 'Pas de mouvement marqué (hausse ou baisse d’au moins 10 %) sur les 6 derniers mois : pas de retracements à calculer.');
    var t = el('table', 'sa-table ct-table');
    var th = el('thead'); var tr = el('tr'); ['Retracement', 'Prix', 'Écart', 'PER à ce prix'].forEach(function (h) { tr.appendChild(el('th', '', h)); }); th.appendChild(tr); t.appendChild(th);
    var tb = el('tbody');
    mv.levels.forEach(function (x) {
      var tr = el('tr');
      [nf(1).format(x.r) + ' %', money(x.price), pct(x.dist), ok(x.pe) ? nf(1).format(x.pe) : '—'].forEach(function (v) { tr.appendChild(el('td', '', v)); });
      tb.appendChild(tr);
    });
    t.appendChild(tb);
    return div('', [el('p', 'ct-move', (mv.kind === 'hausse' ? 'Hausse' : 'Baisse') + ' de ' + nf(1).format(Math.abs(mv.amp)) + ' % en ' + mv.sessions + ' séances : de ' + money(mv.from) + ' (' + frd(mv.from_date) + ') à ' + money(mv.to) + ' (' + frd(mv.to_date) + '). Déjà effacé : ' + nf(0).format(Math.max(0, mv.retraced)) + ' %.'),
      div('sa-scroll', [t]),
      el('p', 'sa-note', mv.kind === 'hausse' ? 'Si le cours « rend » une partie de la hausse, ces niveaux sont ceux que beaucoup d’intervenants surveillent (38,2 %, 50 %, 61,8 % de la hausse). Ce ne sont pas des prévisions.' : 'Si le cours rebondit, ces niveaux correspondent à 23,6 %, 38,2 %, 50 % et 61,8 % de la baisse reprise. Ce ne sont pas des prévisions.')]);
  }

  dash.draw('court', function (box) {
    var r = (SA.mine('court_terme') || [])[0];
    if (!r) {
      box.replaceChildren(div('sa-card', [el('h2', 'sa-h2', 'Analyse de court terme'),
        el('p', '', 'Les cours quotidiens de cette valeur ne sont pas encore téléchargés. Cliquez sur « Actualiser » (serveur lancé avec start.bat) : le dashboard récupère 5 ans de cours jour par jour sur Yahoo Finance et remplit cet onglet.')]));
      return;
    }
    var p = r.perf || {}, ma = r.ma || {};
    var head = div('sa-card', [
      div('sa-card-head', [el('h2', 'sa-h2', 'Court terme — cours quotidiens'), el('span', 'sa-chip', 'repères, pas des prévisions')]),
      div('ct-badges', [el('span', '', 'Tendance courte'), el('b', 'ov-adj ' + r.trend_tone, r.trend), el('span', '', 'Tension'), el('b', 'ov-adj ' + r.tension_tone, r.tension + (ok(r.rsi) ? ' (RSI ' + nf(0).format(r.rsi) + ')' : '')),
        r.days_to !== null && r.days_to !== undefined && r.days_to <= 30 && r.days_to >= 0 ? el('span', 'sa-chip', 'Prochain rendez-vous dans ' + r.days_to + ' j') : null]),
      el('ul', 'ct-lines')]);
    var ul = head.querySelector('.ct-lines'); (r.lines || []).forEach(function (l) { ul.appendChild(el('li', '', l)); });
    head.appendChild(el('p', 'sa-note', 'Cours quotidiens de Yahoo Finance, téléchargés le ' + (r.fetched_at ? frd(r.fetched_at.slice(0, 10)) : '—') + ' (bouton « Actualiser » pour les mettre à jour). Le PER à chaque niveau = prix ÷ bénéfice par action des 12 derniers mois' + (ok(r.eps) ? ' (' + money(r.eps) + ')' : '') + '.'));

    var tiles = div('ov-tiles ct-tiles', [
      tile(pct(p['5']), 'Sur 1 semaine'), tile(pct(p['21']), 'Sur 1 mois'), tile(pct(p['63']), 'Sur 3 mois'), tile(pct(p.ytd), 'Depuis le 1er janvier'),
      tile(pct(ma.gap50), 'Écart à la moyenne 50 jours', ok(ma.m50) ? 'moyenne : ' + money(ma.m50) : ''), tile(pct(ma.gap200), 'Écart à la moyenne 200 jours', ok(ma.m200) ? 'moyenne : ' + money(ma.m200) : 'moins de 200 séances'),
      tile(ok(r.daily_move) ? '± ' + nf(1).format(r.daily_move) + ' %' : '—', 'Mouvement typique par séance', 'médiane sur 3 mois'),
      tile(ok(r.vol_ratio) ? '× ' + nf(2).format(r.vol_ratio) : '—', 'Volume échangé (20 j / 3 mois)', ok(r.vol_ratio) ? (r.vol_ratio > 1.3 ? 'nettement plus d’échanges que d’habitude' : r.vol_ratio < 0.7 ? 'peu d’échanges' : 'activité habituelle') : ''),
      tile(pct(r.dist_hi52), 'Écart au plus haut d’un an', money(r.hi52)), tile(pct(r.dist_lo52), 'Écart au plus bas d’un an', money(r.lo52)),
      tile(ok(r.pe_now) ? nf(1).format(r.pe_now) : 'n.c.', 'PER actuel', ok(r.price_pe_med) && Math.abs(r.price_pe_med / r.last - 1) <= 0.4 ? 'à son PER médian (' + nf(1).format(r.pe_med) + ') : ' + money(r.price_pe_med) : ok(r.pe_med) ? 'PER médian : ' + nf(1).format(r.pe_med) : ''),
      tile(r.base ? nf(0).format(r.base.down) + ' %' : '—', r.base && r.base.zone !== 'neutre' ? 'Plus bas 20 séances après une ' + r.base.zone : 'Périodes de 20 séances en baisse', r.base ? r.base.n + ' cas sur ' + nf(0).format(r.base.years) + ' ans · médiane ' + pct(r.base.median) : 'historique trop court')]);

    var btns = div('ct-span'), cbox = div('sa-chart ct-chart'), rbox = div('sa-chart ct-rsi');
    [['3 mois', 63], ['6 mois', 126], ['1 an', 252]].forEach(function (b) {
      var bt = el('button', 'sa-chip ct-btn' + (span === b[1] ? ' on' : ''), b[0]); bt.type = 'button';
      bt.addEventListener('click', function () { span = b[1]; btns.querySelectorAll('.ct-btn').forEach(function (z) { z.classList.toggle('on', z === bt); }); chart(cbox, r); rsiChart(rbox, r); });
      btns.appendChild(bt);
    });
    var legend = div('ct-legend', [['Cours', C.fg, ''], ['Moyenne 20 j', C.m20, 'dash'], ['Moyenne 50 j', C.m50, ''], ['Moyenne 200 j', C.m200, ''], ['Support (S)', C.sup, 'dash'], ['Résistance (R)', C.res, 'dash']].map(function (l) {
      var s = el('span', 'ct-lg'); var k = el('i', l[2]); k.style.borderTopColor = l[1]; s.appendChild(k); s.appendChild(document.createTextNode(l[0])); return s;
    }));
    var chartCard = div('sa-card', [div('sa-card-head', [el('h2', 'sa-h2', 'Cours et moyennes mobiles'), btns]), legend, cbox, el('h3', 'sa-h3', 'RSI 14 jours'), rbox]);
    box.replaceChildren(head, div('sa-card', [tiles]), chartCard,
      div('sa-grid ov-grid', [div('sa-card', [el('h2', 'sa-h2', 'Supports et résistances'), levelsTable(r),
        el('p', 'sa-note', 'Niveaux où le cours a déjà rebondi ou calé (plus bas et plus hauts locaux de l’année), moyennes 50 et 200 jours, extrêmes d’un an. Les niveaux à moins de 1,5 % les uns des autres sont regroupés.')]),
        div('sa-card', [el('h2', 'sa-h2', 'Dernier mouvement et retracements'), fibTable(r)])]),
      el('p', 'sa-note ov-foot', 'Analyse technique de court terme calculée par des règles fixes. Elle décrit ce que font les cours, elle ne prédit rien. Ce n’est pas un conseil en investissement.'));
    requestAnimationFrame(function () { chart(cbox, r); rsiChart(rbox, r); });
  });
})();
