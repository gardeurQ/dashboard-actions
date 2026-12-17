/* Calculs partagés. Chaque calcul traite tous les tickers présents dans les données
   et renvoie des lignes portant une colonne `ticker`. */
(function () {
  var SA = (window.SA = window.SA || {});
  var r = (SA.round = function (v, d) { var p = Math.pow(10, d || 0); return Math.round(v * p) / p; });
  SA.num = function (v) { if (v === null || v === undefined || v === '') return null; var n = +v; return isNaN(n) ? null : n; };
  SA.byTicker = function (rows) {
    var m = {};
    (rows || []).forEach(function (x) { (m[x.ticker] = m[x.ticker] || []).push(x); });
    return m;
  };
  SA.series = function (rows) {
    return rows.map(function (x) { return { date: x.date, close: +x.close }; })
      .filter(function (x) { return x.close > 0; })
      .sort(function (a, b) { return a.date < b.date ? -1 : 1; });
  };
  function yearsFrom(d0, d) { return (Date.parse(d) - Date.parse(d0)) / (365.25 * 864e5); }
  // Régression linéaire du logarithme du cours sur le temps (tendance exponentielle).
  SA.regression = function (s) {
    var n = s.length, sx = 0, sy = 0, sxx = 0, sxy = 0, i, x, y;
    for (i = 0; i < n; i++) { x = yearsFrom(s[0].date, s[i].date); y = Math.log(s[i].close); sx += x; sy += y; sxx += x * x; sxy += x * y; }
    var b = (n * sxy - sx * sy) / (n * sxx - sx * sx), a = (sy - b * sx) / n, ss = 0;
    for (i = 0; i < n; i++) { x = yearsFrom(s[0].date, s[i].date); var e = Math.log(s[i].close) - (a + b * x); ss += e * e; }
    var sigma = Math.sqrt(ss / Math.max(1, n - 2));
    return { a: a, b: b, sigma: sigma, fit: function (d) { return a + b * yearsFrom(s[0].date, d); } };
  };
  SA.sma = function (v, n) {
    var out = [], sum = 0;
    for (var i = 0; i < v.length; i++) { sum += v[i]; if (i >= n) sum -= v[i - n]; out.push(i >= n - 1 ? sum / n : null); }
    return out;
  };
  SA.ema = function (v, n) {
    var k = 2 / (n + 1), out = [], prev = null;
    for (var i = 0; i < v.length; i++) { prev = prev === null ? v[i] : v[i] * k + prev * (1 - k); out.push(prev); }
    return out;
  };
  // RSI de Wilder.
  SA.rsi = function (v, n) {
    var out = [null], g = 0, l = 0;
    for (var i = 1; i < v.length; i++) {
      var ch = v[i] - v[i - 1], up = Math.max(ch, 0), dn = Math.max(-ch, 0);
      if (i <= n) { g += up / n; l += dn / n; out.push(i === n ? 100 - 100 / (1 + (l === 0 ? 1e9 : g / l)) : null); }
      else { g = (g * (n - 1) + up) / n; l = (l * (n - 1) + dn) / n; out.push(100 - 100 / (1 + (l === 0 ? 1e9 : g / l))); }
    }
    return out;
  };
  // Fonction de répartition de la loi normale (approximation d'Abramowitz et Stegun).
  SA.phi = function (z) {
    var t = 1 / (1 + 0.2316419 * Math.abs(z)), d = 0.3989423 * Math.exp(-z * z / 2);
    var p = d * t * (0.3193815 + t * (-0.3565638 + t * (1.781478 + t * (-1.821256 + t * 1.330274))));
    return z > 0 ? 1 - p : p;
  };
  // Plus bas des 120 derniers mois, puis plus haut atteint depuis ce plus bas.
  SA.swing = function (s) {
    var w = s.slice(-120), lo = w[0], hi, i;
    for (i = 0; i < w.length; i++) if (w[i].close < lo.close) lo = w[i];
    hi = lo;
    for (i = 0; i < w.length; i++) if (w[i].date >= lo.date && w[i].close > hi.close) hi = w[i];
    // Plus bas atteint tout récemment (rebond inférieur à 3 % ou plus bas dans les 3 derniers mois) : on prend le plus haut qui précède (retracement de la baisse).
    if (hi.close - lo.close < 0.03 * lo.close || w.indexOf(lo) >= w.length - 3) {
      for (i = 0; i < w.length; i++) if (w[i].date <= lo.date && w[i].close > hi.close) hi = w[i];
    }
    return { lo: lo, hi: hi, window: w };
  };
  SA.FIB = [0, 23.6, 38.2, 50, 61.8, 78.6, 100];

  // Valeur par action d'un scénario de flux de trésorerie actualisés sur 5 ans.
  SA.dcf = function (p, shares, netDebt) {
    var rev = p.revenue0_m, pv = 0, fcfs = [], fcf = 0, t;
    for (t = 1; t <= 5; t++) {
      var prev = rev; rev = prev * (1 + p.rev_growth / 100);
      var nopat = rev * p.op_margin / 100 * (1 - p.tax_rate / 100);
      fcf = nopat + rev * p.da_pct / 100 - rev * p.capex_pct / 100 + rev * p.other_pct / 100 - (rev - prev) * p.nwc_pct / 100;
      fcfs.push(fcf); pv += fcf / Math.pow(1 + p.wacc / 100, t);
    }
    var tv = fcf * (1 + p.terminal_g / 100) / ((p.wacc - p.terminal_g) / 100);
    var pvtv = tv / Math.pow(1 + p.wacc / 100, 5), ev = pv + pvtv, eq = ev - netDebt;
    return { fcfs: fcfs, pv: pv, tv: tv, pvtv: pvtv, ev: ev, equity: eq, perShare: eq / shares };
  };
  SA.dcfParams = function (row) {
    var o = {};
    ['revenue0_m', 'rev_growth', 'op_margin', 'tax_rate', 'da_pct', 'capex_pct', 'nwc_pct', 'other_pct', 'wacc', 'terminal_g'].forEach(function (k) { o[k] = +row[k]; });
    return o;
  };
})();

dash.calc('technique', {
  title: 'Indicateurs techniques mensuels',
  description: 'Tendance de long terme et ses bandes, moyenne mobile 50 mois, RSI 14 mois et MACD, calculés sur les clôtures mensuelles.',
  inputs: ['prices'],
  fn: (prices) => {
    const SA = window.SA, out = [], g = SA.byTicker(prices);
    Object.keys(g).forEach((tk) => {
      const s = SA.series(g[tk]), reg = SA.regression(s), c = s.map((x) => x.close);
      const ma = SA.sma(c, 50), rsi = SA.rsi(c, 14);
      const rsiAvg = SA.sma(rsi.map((v) => v === null ? 0 : v), 9).map((v, i) => i >= 22 ? v : null);
      const e12 = SA.ema(c, 12), e26 = SA.ema(c, 26), macd = c.map((_, i) => e12[i] - e26[i]), sig = SA.ema(macd, 9);
      const q = (v, d) => v === null ? null : SA.round(v, d);
      s.forEach((x, i) => {
        const f = reg.fit(x.date), b = (k) => SA.round(Math.exp(f + k * reg.sigma), 2);
        out.push({ row_id: tk + ':' + x.date, ticker: tk, date: x.date, close: x.close, fit: b(0), up1: b(1), up2: b(2), dn1: b(-1), dn2: b(-2),
          ma50: q(ma[i], 2), rsi: q(rsi[i], 1), rsi_avg: q(rsiAvg[i], 1),
          macd: i >= 25 ? q(macd[i], 2) : null, macd_signal: i >= 33 ? q(sig[i], 2) : null, macd_hist: i >= 33 ? q(macd[i] - sig[i], 2) : null });
      });
    });
    return out;
  },
});

dash.calc('synthese_technique', {
  title: 'Synthèse technique',
  description: 'Dernier cours, pente de la tendance, écart à la tendance en écarts-types, momentum 12 mois et score de fenêtre d\'entrée (50 % écart à la tendance, 25 % RSI, 25 % position dans le retracement).',
  inputs: ['prices'],
  fn: (prices) => {
    const SA = window.SA, out = [], g = SA.byTicker(prices);
    Object.keys(g).forEach((tk) => {
      const s = SA.series(g[tk]), n = s.length, last = s[n - 1], reg = SA.regression(s), c = s.map((x) => x.close);
      const f = reg.fit(last.date), z = (Math.log(last.close) - f) / reg.sigma;
      const rsi = SA.rsi(c, 14), rsiLast = rsi[n - 1];
      const rsiAvg = n >= 23 ? SA.sma(rsi.map((v) => v === null ? 0 : v), 9)[n - 1] : null;
      const ma = SA.sma(c, 50)[n - 1], sw = SA.swing(s);
      const pos = sw.hi.close > sw.lo.close ? 100 * (last.close - sw.lo.close) / (sw.hi.close - sw.lo.close) : 50;
      const t12 = Date.parse(last.date) - 365.25 * 864e5, p12 = s.find((x) => Math.abs(Date.parse(x.date) - t12) < 20 * 864e5);
      let ref = p12 ? p12.close : null;
      if (!ref) {   // cours clairsemés : estimation entre les deux relevés qui encadrent la date d'il y a un an
        const before = s.filter((x) => Date.parse(x.date) <= t12).pop(), after = s.find((x) => Date.parse(x.date) > t12);
        if (before && after && Date.parse(after.date) - Date.parse(before.date) <= 400 * 864e5) {
          const a = Date.parse(before.date), b = Date.parse(after.date);
          ref = before.close + (after.close - before.close) * (t12 - a) / (b - a);
        }
      }
      const mom = ref ? 100 * (last.close / ref - 1) : null;
      const score = 0.5 * 100 * (1 - SA.phi(z)) + 0.25 * (100 - (rsiLast === null ? 50 : rsiLast)) + 0.25 * (100 - pos);
      const b = (k) => SA.round(Math.exp(f + k * reg.sigma), 0);
      out.push({ row_id: tk, ticker: tk, last_date: last.date, last: last.close, years: Math.floor((Date.parse(last.date) - Date.parse(s[0].date)) / (365.25 * 864e5)),
        trend_pct: SA.round((Math.exp(reg.b) - 1) * 100, 1), sigma_gap: SA.round(z, 1), momentum_12m: mom === null ? null : SA.round(mom, 0),
        entry_score: SA.round(score, 0), rsi: rsiLast === null ? null : SA.round(rsiLast, 1), rsi_avg: rsiAvg === null ? null : SA.round(rsiAvg, 1),
        fit: b(0), up1: b(1), up2: b(2), dn1: b(-1), dn2: b(-2), ma50: ma === null ? null : SA.round(ma, 1),
        swing_low: sw.lo.close, swing_low_date: sw.lo.date, swing_high: sw.hi.close, swing_high_date: sw.hi.date, swing_pos: SA.round(pos, 0) });
    });
    return out;
  },
});

dash.calc('fibonacci', {
  title: 'Niveaux de retracement de Fibonacci',
  description: 'Niveaux calculés entre le plus bas des 120 derniers mois et le plus haut atteint depuis.',
  inputs: ['prices'],
  fn: (prices) => {
    const SA = window.SA, out = [], g = SA.byTicker(prices);
    Object.keys(g).forEach((tk) => {
      const sw = SA.swing(SA.series(g[tk]));
      SA.FIB.forEach((ratio) => out.push({ row_id: tk + ':' + ratio, ticker: tk, ratio: ratio, price: SA.round(sw.hi.close - ratio / 100 * (sw.hi.close - sw.lo.close), 1) }));
    });
    return out;
  },
});

dash.calc('profil_prix', {
  title: 'Temps passé par niveau de cours',
  description: 'Nombre de mois clôturés dans chaque tranche de cours sur les 120 derniers mois.',
  inputs: ['prices'],
  fn: (prices) => {
    const SA = window.SA, out = [], g = SA.byTicker(prices);
    Object.keys(g).forEach((tk) => {
      const w = SA.series(g[tk]).slice(-120), c = w.map((x) => x.close), lo = Math.min.apply(null, c), hi = Math.max.apply(null, c);
      const nb = 20, step = (hi - lo) / nb || 1, bins = [];
      for (let i = 0; i < nb; i++) bins.push(0);
      c.forEach((v) => { bins[Math.min(nb - 1, Math.floor((v - lo) / step))]++; });
      const top = Math.max.apply(null, bins);
      bins.forEach((m, i) => out.push({ row_id: tk + ':' + (i + 1), ticker: tk, bin: i + 1, from: SA.round(lo + i * step, 1), to: SA.round(lo + (i + 1) * step, 1), months: m, is_peak: m === top ? 1 : 0 }));
    });
    return out;
  },
});

dash.calc('fondamentaux', {
  title: 'États financiers sur 5 ans, en milliards',
  description: 'Montants convertis en milliards, plus deux ratios dérivés : distributions (dividendes + rachats) et conversion du résultat net en cash-flow libre.',
  inputs: ['fundamentals'],
  fn: (fundamentals) => {
    const SA = window.SA, n = SA.num;
    const bn = (v) => n(v) === null ? null : SA.round(n(v) / 1000, 3);
    return fundamentals.map((f) => {
      const div = n(f.dividends_paid), bb = n(f.buybacks);
      return { row_id: f.ticker + ':' + f.period, ticker: f.ticker, period: f.period, period_end: f.period_end,
        revenue: bn(f.revenue), operating_income: bn(f.operating_income), net_income: bn(f.net_income), fcf: bn(f.fcf), ocf: bn(f.ocf),
        dividends_paid: bn(f.dividends_paid), buybacks: bn(f.buybacks), returns: div === null || bb === null ? null : SA.round((div + bb) / 1000, 3),
        cash: bn(f.cash), lt_debt: bn(f.lt_debt), equity: bn(f.equity), eps: n(f.eps),
        gross_margin: n(f.gross_margin), op_margin: n(f.op_margin), net_margin: n(f.net_margin), fcf_margin: n(f.fcf_margin),
        fcf_conversion: n(f.net_income) && n(f.fcf) !== null ? SA.round(100 * n(f.fcf) / n(f.net_income), 0) : null,
        roe: n(f.roe), roic: n(f.roic), debt_equity: n(f.debt_equity), debt_ebitda: n(f.debt_ebitda),
        current_ratio: n(f.current_ratio), quick_ratio: n(f.quick_ratio), payout: n(f.payout) };
    });
  },
});

dash.calc('moyennes_valorisation', {
  title: 'Multiples actuels et moyenne des exercices passés',
  description: 'Pour chaque multiple : valeur sur 12 mois, moyenne des exercices annuels disponibles et écart en pourcentage.',
  inputs: ['fundamentals'],
  fn: (fundamentals) => {
    const SA = window.SA, out = [], g = SA.byTicker(fundamentals);
    const metrics = [['pe', 'PER'], ['ps', 'Cours / chiffre d\'affaires'], ['ev_ebitda', 'EV / EBITDA'], ['fcf_yield', 'Rendement du cash-flow libre (%)'], ['div_yield', 'Rendement du dividende (%)']];
    Object.keys(g).forEach((tk) => {
      const years = g[tk].filter((f) => /^\d{4}$/.test(f.period)), cur = g[tk].filter((f) => !/^\d{4}$/.test(f.period))[0];
      metrics.forEach((m) => {
        const vals = years.map((f) => SA.num(f[m[0]])).filter((v) => v !== null);
        if (!vals.length || !cur || SA.num(cur[m[0]]) === null) return;
        const avg = vals.reduce((a, b) => a + b, 0) / vals.length, c = SA.num(cur[m[0]]);
        out.push({ row_id: tk + ':' + m[0], ticker: tk, metric: m[0], label: m[1], current: c, average: SA.round(avg, 2), gap_pct: SA.round(100 * (c / avg - 1), 0), years: vals.length });
      });
    });
    return out;
  },
});

dash.calc('dcf', {
  title: 'Valorisation par les flux de trésorerie actualisés',
  description: 'Pour chaque scénario : flux projetés sur 5 ans, valeur terminale de Gordon, valeur d\'entreprise, dette nette déduite, valeur par action et écart avec le dernier cours.',
  inputs: ['dcf_inputs', 'companies', 'prices'],
  fn: (dcf_inputs, companies, prices) => {
    const SA = window.SA, out = [], px = SA.byTicker(prices);
    dcf_inputs.forEach((row) => {
      const co = companies.filter((c) => c.ticker === row.ticker)[0];
      if (!co) return;
      const d = SA.dcf(SA.dcfParams(row), +co.shares_m, +co.net_debt_m), s = SA.series(px[row.ticker] || []), last = s.length ? s[s.length - 1].close : null;
      const per = SA.round(d.perShare, 0);
      out.push({ row_id: row.ticker + ':' + row.scenario, ticker: row.ticker, scenario: row.scenario, label: row.label,
        fcf_y1: SA.round(d.fcfs[0] / 1000, 3), fcf_y5: SA.round(d.fcfs[4] / 1000, 3), pv_flows: SA.round(d.pv / 1000, 3), pv_terminal: SA.round(d.pvtv / 1000, 3),
        terminal_share: SA.round(100 * d.pvtv / d.ev, 0), ev: SA.round(d.ev / 1000, 3), net_debt: SA.round(+co.net_debt_m / 1000, 3), equity: SA.round(d.equity / 1000, 3),
        per_share: per, price: last, gap_pct: last ? SA.round(100 * (per / last - 1), 0) : null });
    });
    return out;
  },
});

dash.calc('dcf_sensibilite', {
  title: 'Sensibilité du scénario central',
  description: 'Valeur par action du scénario central quand le taux d\'actualisation et la croissance terminale varient.',
  inputs: ['dcf_inputs', 'companies'],
  fn: (dcf_inputs, companies) => {
    const SA = window.SA, out = [];
    dcf_inputs.filter((x) => x.scenario === 'base').forEach((row) => {
      const co = companies.filter((c) => c.ticker === row.ticker)[0];
      if (!co) return;
      [-1, -0.5, 0, 0.5, 1].forEach((dw) => [-1, -0.5, 0, 0.5, 1].forEach((dg) => {
        const p = SA.dcfParams(row); p.wacc += dw; p.terminal_g += dg;
        out.push({ row_id: row.ticker + ':' + SA.round(p.wacc, 1) + ':' + SA.round(p.terminal_g, 1), ticker: row.ticker, wacc: SA.round(p.wacc, 1), terminal_g: SA.round(p.terminal_g, 1), per_share: SA.round(SA.dcf(p, +co.shares_m, +co.net_debt_m).perShare, 0) });
      }));
    });
    return out;
  },
});

dash.calc('dcf_impact', {
  title: 'Hypothèses qui pèsent le plus',
  description: 'Valeur par action du scénario central quand une seule hypothèse varie d\'un point de pourcentage en moins ou en plus.',
  inputs: ['dcf_inputs', 'companies'],
  fn: (dcf_inputs, companies) => {
    const SA = window.SA, out = [];
    const drivers = [['op_margin', 'Marge opérationnelle'], ['wacc', 'Taux d\'actualisation'], ['capex_pct', 'Investissements / chiffre d\'affaires'], ['terminal_g', 'Croissance terminale'], ['rev_growth', 'Croissance du chiffre d\'affaires'], ['tax_rate', 'Taux d\'impôt']];
    dcf_inputs.filter((x) => x.scenario === 'base').forEach((row) => {
      const co = companies.filter((c) => c.ticker === row.ticker)[0];
      if (!co) return;
      const val = (k, d) => { const p = SA.dcfParams(row); p[k] += d; return SA.round(SA.dcf(p, +co.shares_m, +co.net_debt_m).perShare, 0); };
      drivers.forEach((d) => { const lo = val(d[0], -1), hi = val(d[0], 1); out.push({ row_id: row.ticker + ':' + d[0], ticker: row.ticker, driver: d[0], label: d[1], minus_1pt: lo, plus_1pt: hi, spread: Math.abs(hi - lo) }); });
    });
    return out.sort((a, b) => b.spread - a.spread);
  },
});
