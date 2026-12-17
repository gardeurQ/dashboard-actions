/* Graphiques. Chaque dessin se redessine entièrement à chaque appel. */
(function () {
  var SA = window.SA, C = { fg: '#f4f1ea', mut: '#b0a798', red: '#ff5a4f', green: '#3ecf8e', gold: '#e8b04a', blue: '#4d9bff', orange: '#f5a623', purple: '#a78bfa', teal: '#2dd4bf', grid: 'rgba(255,255,255,.08)' };
  var monthFmt = d3.utcFormat('%m/%Y'), D = function (s) { return new Date(s + 'T00:00:00Z'); };

  function base(el, H, m, label) {
    var W = Math.max(260, el.clientWidth || 600);
    el.replaceChildren();
    var svg = d3.select(el).append('svg').attr('class', 'sa-svg').attr('width', W).attr('height', H).attr('viewBox', '0 0 ' + W + ' ' + H).attr('role', 'img').attr('aria-label', label);
    return { svg: svg, W: W, H: H, m: m, iw: W - m.l - m.r, ih: H - m.t - m.b };
  }
  function axes(b, x, y, yFmt, yTicks) {
    var g = b.svg.append('g').attr('class', 'sa-axis');
    g.append('g').attr('transform', 'translate(0,' + (b.H - b.m.b) + ')').call(d3.axisBottom(x).ticks(Math.max(3, Math.floor(b.iw / 80))).tickSize(0).tickPadding(8)).call(function (s) { s.select('.domain').remove(); });
    g.append('g').attr('transform', 'translate(' + b.m.l + ',0)').call(d3.axisLeft(y).ticks(yTicks || 5).tickSize(-b.iw).tickPadding(6).tickFormat(yFmt)).call(function (s) { s.select('.domain').remove(); });
  }
  function line(b, rows, x, y, key, color, width, dash_) {
    var pts = rows.filter(function (r) { return r[key] !== null && r[key] !== undefined; });
    b.svg.append('path').attr('fill', 'none').style('stroke', color).attr('stroke-width', width || 1.5).attr('stroke-dasharray', dash_ || null)
      .attr('d', d3.line().x(function (r) { return x(D(r.date)); }).y(function (r) { return y(r[key]); })(pts));
  }
  // Infobulle : ligne verticale et étiquette sur le point le plus proche du pointeur.
  function hover(el, b, rows, x, lines) {
    var tip = SA.el('div', 'sa-tip'); tip.hidden = true; el.appendChild(tip);
    var rule = b.svg.append('line').attr('y1', b.m.t).attr('y2', b.H - b.m.b).style('stroke', 'rgba(255,255,255,.35)').attr('stroke-dasharray', '3 3').style('display', 'none');
    var bis = d3.bisector(function (r) { return D(r.date); }).center;
    b.svg.append('rect').attr('x', b.m.l).attr('y', b.m.t).attr('width', b.iw).attr('height', b.ih).attr('fill', 'transparent')
      .on('pointermove', function (ev) {
        var px = d3.pointer(ev)[0], r = rows[bis(rows, x.invert(px))];
        if (!r) return;
        var cx = x(D(r.date));
        rule.attr('x1', cx).attr('x2', cx).style('display', null);
        tip.replaceChildren(SA.el('div', 'sa-tip-h', monthFmt(D(r.date))));
        lines(r).forEach(function (l) { if (l[1] !== '—') tip.appendChild(SA.el('div', '', l[0] + ' : ' + l[1])); });
        tip.hidden = false;
        var tw = tip.offsetWidth;
        tip.style.left = Math.min(b.W - tw - 4, Math.max(4, cx + (cx > b.W / 2 ? -tw - 10 : 10))) + 'px';
        tip.style.top = b.m.t + 4 + 'px';
      })
      .on('pointerleave', function () { tip.hidden = true; rule.style('display', 'none'); });
  }
  // Écarte les étiquettes de droite pour qu'elles ne se chevauchent pas.
  function spread(items, minGap, lo, hi) {
    items.sort(function (a, b) { return a.y - b.y; });
    for (var i = 1; i < items.length; i++) if (items[i].y - items[i - 1].y < minGap) items[i].y = items[i - 1].y + minGap;
    var over = items.length ? items[items.length - 1].y - hi : 0;
    if (over > 0) for (i = items.length - 1; i >= 0; i--) { items[i].y -= over; if (i > 0 && items[i].y - items[i - 1].y >= minGap) break; }
    for (i = items.length - 2; i >= 0; i--) if (items[i + 1].y - items[i].y < minGap) items[i].y = items[i + 1].y - minGap;
    return items;
  }
  function tags(b, items, x0) {
    spread(items, 17, b.m.t + 8, b.H - b.m.b - 2).forEach(function (it) {
      var g = b.svg.append('g').attr('transform', 'translate(' + x0 + ',' + it.y + ')');
      g.append('rect').attr('x', 0).attr('y', -8).attr('width', 46).attr('height', 16).attr('rx', 5).style('fill', it.bg).style('opacity', it.solid ? 1 : .22);
      g.append('text').attr('x', 23).attr('y', 4).attr('text-anchor', 'middle').style('fill', it.solid ? '#14110c' : it.bg).style('font-size', '11px').style('font-weight', 700).text(it.text);
    });
  }

  // ---------- jauges
  dash.draw('gauge', function (el) {
    var rows = SA.mine('synthese_technique'), row = rows && rows[0], kind = el.getAttribute('data-kind');
    if (!row) return SA.dashOut(el);
    var entry = kind === 'entry', v = entry ? row.entry_score : row.momentum_12m;
    if (v === null || v === undefined) return SA.dashOut(el);
    var lo = entry ? 0 : -50, hi = entry ? 100 : 50, t = Math.max(0, Math.min(1, (v - lo) / (hi - lo)));
    el.replaceChildren();
    var W = 118, H = 84, cx = W / 2, cy = 58, R = 44;
    var svg = d3.select(el).append('svg').attr('class', 'sa-svg').attr('width', W).attr('height', H).attr('viewBox', '0 0 ' + W + ' ' + H).attr('role', 'img')
      .attr('aria-label', (entry ? 'Fenêtre d\'entrée ' : 'Momentum sur 12 mois ') + SA.fmt(v, entry ? 'int' : 'pct0s'));
    var arc = d3.arc().innerRadius(R - 7).outerRadius(R).cornerRadius(3), a = function (p) { return -Math.PI / 2 + p * Math.PI; };
    [[0, .32, C.red], [.34, .66, C.orange], [.68, 1, C.green]].forEach(function (s) {
      svg.append('path').attr('transform', 'translate(' + cx + ',' + cy + ')').attr('d', arc({ startAngle: a(s[0]), endAngle: a(s[1]) })).style('fill', s[2]);
    });
    var ang = a(t) - Math.PI / 2;
    svg.append('line').attr('x1', cx).attr('y1', cy).attr('x2', cx + (R - 12) * Math.cos(ang)).attr('y2', cy + (R - 12) * Math.sin(ang)).style('stroke', C.fg).attr('stroke-width', 3).attr('stroke-linecap', 'round');
    svg.append('circle').attr('cx', cx).attr('cy', cy).attr('r', 4).style('fill', C.fg);
    var txt = svg.append('text').attr('x', cx).attr('y', cy + 22).attr('text-anchor', 'middle').style('fill', t < .33 ? C.red : t < .67 ? C.orange : C.green).style('font-size', '17px').style('font-weight', 800)
      .text(SA.fmt(v, entry ? 'int' : 'pct0s'));
    SA.mark(txt.node(), 'synthese_technique', entry ? 'entry_score' : 'momentum_12m', row.row_id);
    if (entry) svg.append('text').attr('x', cx + 22).attr('y', cy + 22).style('fill', C.mut).style('font-size', '11px').text('/100');
  });

  // ---------- droite de régression
  dash.draw('reg', function (el) {
    var rows = SA.mine('technique');
    if (!rows || !rows.length) return SA.dashOut(el);
    var sym = SA.sym(), b = base(el, 330, { t: 12, r: 60, b: 26, l: 46 }, 'Cours mensuel, tendance de long terme et bandes à un et deux écarts-types');
    var last = rows[rows.length - 1];
    var x = d3.scaleUtc().domain([D(rows[0].date), D(last.date)]).range([b.m.l, b.W - b.m.r]);
    var y = d3.scaleLinear().domain([d3.min(rows, function (r) { return Math.min(r.close, r.dn2); }) * .9, d3.max(rows, function (r) { return Math.max(r.close, r.up2); }) * 1.06]).nice().range([b.H - b.m.b, b.m.t]);
    axes(b, x, y, function (v) { return v + ' ' + sym; });
    var band = function (k0, k1, color, op) {
      b.svg.append('path').style('fill', color).style('opacity', op).attr('d', d3.area().x(function (r) { return x(D(r.date)); }).y0(function (r) { return y(r[k0]); }).y1(function (r) { return y(r[k1]); })(rows));
    };
    band('up1', 'up2', C.red, .22); band('fit', 'up1', C.red, .10); band('dn1', 'fit', C.green, .10); band('dn2', 'dn1', C.green, .22);
    line(b, rows, x, y, 'up2', C.red, 1.2); line(b, rows, x, y, 'up1', C.orange, 1, '4 4');
    line(b, rows, x, y, 'dn1', C.green, 1, '4 4'); line(b, rows, x, y, 'dn2', C.green, 1.2);
    line(b, rows, x, y, 'fit', '#ffffff', 1.8); line(b, rows, x, y, 'close', C.blue, 1.8);
    b.svg.append('circle').attr('cx', x(D(last.date))).attr('cy', y(last.close)).attr('r', 3.5).style('fill', C.blue);
    var tg = function (k, color, solid) { return { y: y(last[k]), text: SA.fmt(last[k], 'int') + ' ' + sym, bg: color, solid: solid }; };
    tags(b, [tg('close', C.blue, true), tg('up2', C.red), tg('up1', C.orange), tg('fit', '#ffffff'), tg('dn1', C.green), tg('dn2', C.green)], b.W - b.m.r + 8);
    hover(el, b, rows, x, function (r) {
      return [['Cours', SA.fmt(r.close, 'money2')], ['Tendance', SA.fmt(r.fit, 'money2')], ['+2 écarts-types', SA.fmt(r.up2, 'money2')], ['−2 écarts-types', SA.fmt(r.dn2, 'money2')]];
    });
  });

  // ---------- retracement de Fibonacci
  dash.draw('fib', function (el) {
    var all = SA.mine('technique'), fib = SA.mine('fibonacci'), prof = SA.mine('profil_prix');
    if (!all || !all.length || !fib || !prof) return SA.dashOut(el);
    var rows = all.slice(-120), sym = SA.sym(), b = base(el, 280, { t: 12, r: 12, b: 26, l: 46 }, 'Cours sur dix ans, moyenne mobile 50 mois, niveaux de Fibonacci et temps passé à chaque niveau de cours');
    var x = d3.scaleUtc().domain([D(rows[0].date), D(rows[rows.length - 1].date)]).range([b.m.l, b.W - b.m.r]);
    var lo = d3.min(fib, function (f) { return f.price; }), hi = d3.max(fib, function (f) { return f.price; });
    rows.forEach(function (r) { [r.close, r.ma50].forEach(function (v) { if (v !== null && v !== undefined) { lo = Math.min(lo, v); hi = Math.max(hi, v); } }); });
    var y = d3.scaleLinear().domain([lo - (hi - lo) * .08, hi + (hi - lo) * .08]).range([b.H - b.m.b, b.m.t]);
    axes(b, x, y, function (v) { return v + ' ' + sym; });
    var pw = d3.scaleLinear().domain([0, d3.max(prof, function (p) { return p.months; })]).range([0, b.iw * .24]);
    prof.forEach(function (p) {
      var y1 = y(p.to), y0 = y(p.from);
      b.svg.append('rect').attr('x', b.m.l).attr('y', y1 + .5).attr('width', pw(p.months)).attr('height', Math.max(1, y0 - y1 - 1)).style('fill', p.is_peak ? C.gold : '#ffffff').style('opacity', p.is_peak ? .55 : .16);
    });
    fib.forEach(function (f) {
      var yy = y(f.price);
      b.svg.append('line').attr('x1', b.m.l).attr('x2', b.W - b.m.r).attr('y1', yy).attr('y2', yy).style('stroke', C.gold).attr('stroke-width', 1).attr('stroke-dasharray', '5 4').style('opacity', .75);
      var t = b.svg.append('text').attr('x', b.m.l + b.iw * .27).attr('y', yy - 3).style('fill', C.gold).style('font-size', '10.5px').style('font-weight', 600).style('paint-order', 'stroke').style('stroke', '#17130d').attr('stroke-width', 3);
      t.text(SA.fmt(f.ratio, f.ratio === Math.round(f.ratio) ? 'pct0' : 'pct1') + ' · ' + SA.fmt(f.price, 'money1'));
    });
    line(b, rows, x, y, 'ma50', C.orange, 1.5); line(b, rows, x, y, 'close', C.teal, 1.9);
    hover(el, b, rows, x, function (r) { return [['Cours', SA.fmt(r.close, 'money2')], ['Moyenne 50 mois', SA.fmt(r.ma50, 'money2')]]; });
  });

  // ---------- MACD
  dash.draw('macd', function (el) {
    var all = SA.mine('technique');
    if (!all || !all.length) return SA.dashOut(el);
    var rows = all.filter(function (r) { return r.macd_hist !== null; });
    if (rows.length < 6) { var p = document.createElement('p'); p.className = 'sa-note'; p.textContent = 'Historique trop court pour un MACD lisible (il faut environ 40 clôtures mensuelles).'; return el.replaceChildren(p); }
    var b = base(el, 140, { t: 8, r: 12, b: 24, l: 46 }, 'MACD mensuel, ligne de signal et histogramme');
    var x = d3.scaleUtc().domain([D(rows[0].date), D(rows[rows.length - 1].date)]).range([b.m.l, b.W - b.m.r]);
    var ext = d3.max(rows, function (r) { return Math.max(Math.abs(r.macd), Math.abs(r.macd_signal), Math.abs(r.macd_hist)); }) * 1.1;
    var y = d3.scaleLinear().domain([-ext, ext]).range([b.H - b.m.b, b.m.t]);
    axes(b, x, y, function (v) { return v; }, 4);
    var bw = Math.max(1, b.iw / rows.length - .6);
    rows.forEach(function (r) {
      b.svg.append('rect').attr('x', x(D(r.date)) - bw / 2).attr('width', bw).attr('y', Math.min(y(0), y(r.macd_hist))).attr('height', Math.abs(y(r.macd_hist) - y(0))).style('fill', r.macd_hist >= 0 ? C.green : C.red).style('opacity', .55);
    });
    line(b, rows, x, y, 'macd', C.blue, 1.5); line(b, rows, x, y, 'macd_signal', C.orange, 1.3);
    hover(el, b, rows, x, function (r) { return [['MACD', SA.fmt(r.macd, 'd2')], ['Signal', SA.fmt(r.macd_signal, 'd2')], ['Histogramme', SA.fmt(r.macd_hist, 'd2')]]; });
  });

  // ---------- RSI
  dash.draw('rsi', function (el) {
    var all = SA.mine('technique');
    if (!all || !all.length) return SA.dashOut(el);
    var rows = all.filter(function (r) { return r.rsi !== null; });
    if (rows.length < 6) { var p = document.createElement('p'); p.className = 'sa-note'; p.textContent = 'Historique trop court pour un RSI lisible.'; return el.replaceChildren(p); }
    var b = base(el, 140, { t: 8, r: 12, b: 24, l: 46 }, 'RSI 14 mois et sa moyenne sur 9 mois, avec les seuils 30 et 70');
    var x = d3.scaleUtc().domain([D(rows[0].date), D(rows[rows.length - 1].date)]).range([b.m.l, b.W - b.m.r]);
    var y = d3.scaleLinear().domain([10, 90]).range([b.H - b.m.b, b.m.t]);
    b.svg.append('rect').attr('x', b.m.l).attr('width', b.iw).attr('y', y(70)).attr('height', y(30) - y(70)).style('fill', C.purple).style('opacity', .10);
    var g = b.svg.append('g').attr('class', 'sa-axis');
    g.append('g').attr('transform', 'translate(0,' + (b.H - b.m.b) + ')').call(d3.axisBottom(x).ticks(Math.max(3, Math.floor(b.iw / 80))).tickSize(0).tickPadding(8)).call(function (s) { s.select('.domain').remove(); });
    g.append('g').attr('transform', 'translate(' + b.m.l + ',0)').call(d3.axisLeft(y).tickValues([30, 50, 70]).tickSize(-b.iw).tickPadding(6)).call(function (s) { s.select('.domain').remove(); });
    line(b, rows, x, y, 'rsi_avg', C.orange, 1.3); line(b, rows, x, y, 'rsi', C.purple, 1.6);
    hover(el, b, rows, x, function (r) { return [['RSI', SA.fmt(r.rsi, 'd1')], ['Moyenne 9 mois', SA.fmt(r.rsi_avg, 'd1')]]; });
  });

  // ---------- barres par période (chiffre d'affaires + marge ; cash-flow libre + distributions)
  function bars(el, rows, series, lineKey, label) {
    var b = base(el, 230, { t: 26, r: 10, b: 26, l: 10 }, label);
    var x0 = d3.scaleBand().domain(rows.map(function (r) { return r.period; })).range([b.m.l, b.W - b.m.r]).padding(.28);
    var x1 = d3.scaleBand().domain(series.map(function (s) { return s.key; })).range([0, x0.bandwidth()]).padding(.08);
    var top = d3.max(rows, function (r) { return d3.max(series, function (s) { return r[s.key] || 0; }); });
    var bot = d3.min(rows, function (r) { return d3.min(series, function (s) { return r[s.key] === null ? 0 : Math.min(0, r[s.key]); }); });
    var y = d3.scaleLinear().domain([bot * 1.12, top * (lineKey ? 1.45 : 1.12)]).range([b.H - b.m.b, b.m.t]);
    var tip = SA.el('div', 'sa-tip'); tip.hidden = true;
    rows.forEach(function (r) {
      series.forEach(function (s) {
        if (r[s.key] === null) return;
        var bx = x0(r.period) + x1(s.key);
        b.svg.append('rect').attr('x', bx).attr('width', x1.bandwidth()).attr('y', Math.min(y(r[s.key]), y(0))).attr('height', Math.abs(y(0) - y(r[s.key]))).attr('rx', 3).style('fill', s.color)
          .on('pointermove', function () {
            tip.replaceChildren(SA.el('div', 'sa-tip-h', r.period), SA.el('div', '', s.name + ' : ' + SA.fmt(r[s.key], 'bn')));
            tip.hidden = false; tip.style.left = Math.min(b.W - tip.offsetWidth - 4, bx) + 'px'; tip.style.top = Math.max(0, y(r[s.key]) - 44) + 'px';
          }).on('pointerleave', function () { tip.hidden = true; });
        if (x1.bandwidth() >= 22) SA.mark(b.svg.append('text').attr('x', bx + x1.bandwidth() / 2).attr('y', y(r[s.key]) - 4).attr('text-anchor', 'middle').style('fill', C.fg).style('font-size', '10.5px').text(SA.fmt(r[s.key], 'amt')).node(), 'fondamentaux', s.key, r.row_id);
      });
      b.svg.append('text').attr('x', x0(r.period) + x0.bandwidth() / 2).attr('y', b.H - 8).attr('text-anchor', 'middle').style('fill', C.mut).style('font-size', '11px').text(r.period);
    });
    if (lineKey) {
      var ext = d3.extent(rows, function (r) { return r[lineKey]; }), yl = d3.scaleLinear().domain([ext[0] - 2, ext[1] + 2]).range([b.m.t + 46, b.m.t + 10]);
      b.svg.append('path').attr('fill', 'none').style('stroke', C.gold).attr('stroke-width', 2).attr('d', d3.line().x(function (r) { return x0(r.period) + x0.bandwidth() / 2; }).y(function (r) { return yl(r[lineKey]); })(rows));
      rows.forEach(function (r) {
        var cx = x0(r.period) + x0.bandwidth() / 2;
        b.svg.append('circle').attr('cx', cx).attr('cy', yl(r[lineKey])).attr('r', 3).style('fill', C.gold);
        SA.mark(b.svg.append('text').attr('x', cx).attr('y', yl(r[lineKey]) - 7).attr('text-anchor', 'middle').style('fill', C.gold).style('font-size', '10.5px').style('font-weight', 700).text(SA.fmt(r[lineKey], 'pct1')).node(), 'fondamentaux', lineKey, r.row_id);
      });
    }
    el.appendChild(tip);
  }
  dash.draw('rev', function (el) {
    var rows = SA.mine('fondamentaux');
    if (!rows || !rows.length) return SA.dashOut(el);
    bars(el, rows, [{ key: 'revenue', name: 'Chiffre d\'affaires', color: C.blue }], 'op_margin', 'Chiffre d\'affaires par période et marge opérationnelle');
  });
  dash.draw('cash', function (el) {
    var rows = SA.mine('fondamentaux');
    if (!rows) return SA.dashOut(el);
    var withRet = rows.filter(function (r) { return r.returns !== null; });
    if (withRet.length) return bars(el, withRet, [{ key: 'fcf', name: 'Cash-flow libre', color: C.teal }, { key: 'returns', name: 'Dividendes et rachats', color: C.orange }], null, 'Cash-flow libre comparé aux dividendes et rachats, par exercice');
    rows = rows.filter(function (r) { return r.fcf !== null; });
    if (!rows.length) return SA.dashOut(el);
    bars(el, rows, [{ key: 'fcf', name: 'Cash-flow libre (dividendes et rachats non disponibles)', color: C.teal }], null, 'Cash-flow libre par exercice ; les montants de dividendes et de rachats ne sont pas disponibles pour cette valeur');
  });

  // ---------- valeur par action des trois scénarios face au cours
  dash.draw('dcfbar', function (el) {
    var rows = SA.mine('dcf');
    if (!rows || !rows.length) return SA.dashOut(el);
    var sym = SA.sym(), b = base(el, 150, { t: 22, r: 56, b: 8, l: 86 }, 'Valeur par action des scénarios pessimiste, central et optimiste comparée au dernier cours');
    var price = rows[0].price, top = Math.max(price || 0, d3.max(rows, function (r) { return r.per_share; })) * 1.05;
    var x = d3.scaleLinear().domain([0, top]).range([b.m.l, b.W - b.m.r]);
    var y = d3.scaleBand().domain(rows.map(function (r) { return r.label; })).range([b.m.t, b.H - b.m.b]).padding(.3);
    var col = { bear: C.red, base: C.gold, bull: C.green };
    rows.forEach(function (r) {
      b.svg.append('text').attr('x', b.m.l - 8).attr('y', y(r.label) + y.bandwidth() / 2 + 4).attr('text-anchor', 'end').style('fill', C.mut).style('font-size', '12px').text(r.label);
      b.svg.append('rect').attr('x', b.m.l).attr('y', y(r.label)).attr('width', Math.max(1, x(r.per_share) - b.m.l)).attr('height', y.bandwidth()).attr('rx', 4).style('fill', col[r.scenario] || C.blue).style('opacity', .85);
      SA.mark(b.svg.append('text').attr('x', x(r.per_share) + 6).attr('y', y(r.label) + y.bandwidth() / 2 + 4).style('fill', C.fg).style('font-size', '12px').style('font-weight', 700).text(SA.fmt(r.per_share, 'int') + ' ' + sym).node(), 'dcf', 'per_share', r.row_id);
    });
    if (price) {
      b.svg.append('line').attr('x1', x(price)).attr('x2', x(price)).attr('y1', b.m.t - 6).attr('y2', b.H - b.m.b).style('stroke', C.fg).attr('stroke-width', 1.5).attr('stroke-dasharray', '4 3');
      b.svg.append('text').attr('x', x(price)).attr('y', b.m.t - 10).attr('text-anchor', 'middle').style('fill', C.fg).style('font-size', '11px').text('Dernier cours ' + SA.fmt(price, 'money2'));
    }
  });
})();
