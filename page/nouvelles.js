/* Onglet « Agenda et nouvelles » : ce que le marché attend, avis d'analystes récents, nouvelles classées ou expliquées.
   Données : data/nouvelles.json (tools/nouvelles.py) ; explication rédigée par l'agent dans nouvelles/<TICKER>.json. */
(function () {
  var SA = window.SA, el = SA.el;
  var MOIS = ['janv.', 'févr.', 'mars', 'avr.', 'mai', 'juin', 'juil.', 'août', 'sept.', 'oct.', 'nov.', 'déc.'];
  function frDate(s) { if (!s) return '—'; var p = String(s).slice(0, 10).split('-'); return (+p[2]) + ' ' + MOIS[+p[1] - 1] + ' ' + p[0]; }
  function div(cls, kids) { var d = el('div', cls); (kids || []).forEach(function (k) { if (k) d.appendChild(typeof k === 'string' ? document.createTextNode(k) : k); }); return d; }
  function tone(s) { return { 'positif': 'good', 'négatif': 'bad', 'neutre': 'mid', 'incertain': 'mid', 'à lire': 'unk' }[s] || 'unk'; }
  function badge(txt, cls) { return el('span', 'nv-b ' + (cls || ''), txt); }
  function impBadge(i, word) { var k = { fort: 'hi', forte: 'hi', moyen: 'md', moyenne: 'md', faible: 'lo' }[i] || 'lo'; return badge((word || 'Impact') + ' ' + i, 'imp ' + k); }
  function link(txt, url) { if (!url) return el('span', '', txt); var a = el('a', '', txt); a.href = url; a.target = '_blank'; a.rel = 'noopener noreferrer'; return a; }
  function kv(label, txt, cls) { if (!txt) return null; return div('nv-kv ' + (cls || ''), [el('b', '', label), el('span', '', txt)]); }
  function row() { return SA.mine('nouvelles') && SA.mine('nouvelles')[0]; }
  function agentBtn(label) {
    var b = el('button', 'sa-btn sa-btn-main', label); b.type = 'button';
    b.onclick = function () { window.SAJob && window.SAJob('nouvelles', 'Nouvelles expliquées', 'L’agent lit la presse des 30 derniers jours et ce que les analystes attendent des prochains rendez-vous, puis rédige l’explication… (souvent 5 à 15 minutes avec un modèle local)'); };
    return b;
  }

  // ------------------------------------------------ ce que le marché attend
  dash.draw('attendus', function (box) {
    var r = row(); if (!r) { box.replaceChildren(); return; }
    var ia = r.ia && !r.ia.invalid ? r.ia : null, nodes = [];
    if (ia && ia.resume) nodes.push(div('nv-resume', [el('b', '', 'En ce moment : '), document.createTextNode(ia.resume)]));
    var iaAtt = ia ? (ia.attendus || []) : [];
    var used = {}, match = {}, evs = r.attendus || [];
    iaAtt.forEach(function (a, i) {   // chaque explication de l'agent va au rendez-vous de l'agenda le plus proche (10 jours d'écart au plus)
      var bi = -1, best = 10 * 864e5;
      evs.forEach(function (e, j) { var g = a.date ? Math.abs(Date.parse(a.date) - Date.parse(e.date)) : Infinity; if (match[j] === undefined && g <= best) { best = g; bi = j; } });
      if (bi >= 0) { match[bi] = i; used[i] = 1; }
    });
    evs.forEach(function (e, j) {
      var x = match[j] !== undefined ? iaAtt[match[j]] : null;
      var card = div('nv-ev');
      card.appendChild(div('nv-ev-h', [el('span', 'nv-date', frDate(e.date) + (e.days !== null ? ' · ' + (e.days === 0 ? "aujourd'hui" : e.days === 1 ? 'demain' : 'dans ' + e.days + ' j') : '')),
        el('b', '', (x && x.evenement) || e.event), e.estimated ? badge('date estimée', 'lo') : null, impBadge((x && x.importance) || e.importance, 'Importance')]));
      if (x && x.attendu) card.appendChild(kv('Ce qui est attendu', x.attendu));
      if ((e.attendu || []).length) card.appendChild(div('nv-kv', [el('b', '', 'Consensus'), div('', e.attendu.map(function (l) { return el('div', 'nv-cl', l); }))]));
      card.appendChild(kv('Bien accueilli si', (x && x.positif_si) || e.positif_si, 'good'));
      card.appendChild(kv('Mal accueilli si', (x && x.negatif_si) || e.negatif_si, 'bad'));
      if (e.note) card.appendChild(el('p', 'sa-note', e.note));
      if (x && x.source) card.appendChild(el('p', 'sa-note', 'Attentes décrites par : ' + x.source));
      nodes.push(card);
    });
    iaAtt.forEach(function (x, i) {   // rendez-vous trouvés par l'agent qui ne sont pas dans l'agenda (vote d'une loi, décision…)
      if (used[i]) return;
      var card = div('nv-ev');
      card.appendChild(div('nv-ev-h', [el('span', 'nv-date', x.date ? frDate(x.date) : 'date à préciser'), el('b', '', x.evenement), impBadge(x.importance, 'Importance')]));
      card.appendChild(kv('Ce qui est attendu', x.attendu));
      card.appendChild(kv('Bien accueilli si', x.positif_si, 'good'));
      card.appendChild(kv('Mal accueilli si', x.negatif_si, 'bad'));
      if (x.source) card.appendChild(el('p', 'sa-note', 'Source : ' + x.source));
      nodes.push(card);
    });
    if (!(r.attendus || []).length && !iaAtt.length) nodes.push(el('p', 'sa-note', r.has_live ? 'Aucun rendez-vous connu dans les prochains mois.' : 'Cliquez sur « Actualiser » pour relever les prochaines dates et le consensus.'));
    if (ia && ((ia.moteurs_hausse || []).length || (ia.risques_baisse || []).length)) {
      var g = div('nv-two');
      [['Ce qui pourrait faire monter le cours', ia.moteurs_hausse, 'good'], ['Ce qui pourrait le faire baisser', ia.risques_baisse, 'bad']].forEach(function (c) {
        var b = div('nv-col ' + c[2], [el('h3', 'sa-h3', c[0])]); var ul = el('ul'); (c[1] || []).forEach(function (t) { ul.appendChild(el('li', '', t)); }); b.appendChild(ul); g.appendChild(b);
      });
      nodes.push(g);
    }
    if ((r.surveiller || []).length && !ia) nodes.push(div('nv-watch', [el('b', '', 'Points que suit la fiche : '), document.createTextNode(r.surveiller.join(' · '))]));
    var foot = div('nv-foot', [agentBtn(ia ? 'Mettre à jour l’explication par l’agent' : 'Faire expliquer les nouvelles par l’agent')]);
    foot.appendChild(el('span', 'sa-note', ia ? 'Explication rédigée par l’agent le ' + frDate(ia.date) + (ia.age_days > 14 ? ' (il y a ' + ia.age_days + ' jours : elle date un peu)' : '') + '.'
      : r.ia && r.ia.invalid ? 'Le fichier de l’agent contient des erreurs : ' + r.ia.invalid.join(' ; ') : 'Sans l’agent : consensus de Yahoo Finance et règles générales. Avec l’agent : attentes précises tirées de la presse et des notes d’analystes.'));
    nodes.push(foot);
    box.replaceChildren.apply(box, nodes);
  });

  // ------------------------------------------------ avis d'analystes récents
  dash.draw('analystes', function (box) {
    var r = row(), xs = r ? r.analystes || [] : [];
    box.parentNode.style.display = xs.length ? '' : 'none';
    box.replaceChildren.apply(box, xs.map(function (a) {
      return div('nv-an', [el('span', 'nv-date', frDate(a.date)), badge(a.sens, 'ov-adj ' + tone(a.sens)), el('span', '', a.text)]);
    }));
  });

  // ------------------------------------------------ nouvelles
  dash.draw('nouvelles', function (box) {
    var r = row(); if (!r) { box.replaceChildren(el('p', 'sa-note', 'Pas de nouvelles relevées : cliquez sur « Actualiser ».')); return; }
    var ia = r.ia && !r.ia.invalid ? r.ia : null, nodes = [];
    if (ia) {
      nodes.push(el('h3', 'sa-h3', 'Expliquées par l’agent'));
      (ia.nouvelles || []).forEach(function (n) {
        var it = div('nv-item');
        it.appendChild(div('nv-item-h', [badge(n.sens, 'ov-adj ' + tone(n.sens)), impBadge(n.impact), badge(n.horizon, 'lo'), el('span', 'nv-date', frDate(n.date))]));
        it.appendChild(div('nv-t', [link(n.titre, n.url)]));
        it.appendChild(el('p', 'nv-ex', n.explication));
        it.appendChild(kv('Pourquoi ça compte', n.pourquoi));
        it.appendChild(el('div', 'sa-item-m', 'Source : ' + n.source));
        nodes.push(it);
      });
    }
    var yn = r.news || [];
    if (yn.length) {
      nodes.push(el('h3', 'sa-h3', ia ? 'Autres titres relevés sur Yahoo Finance' : 'Titres relevés sur Yahoo Finance'));
      yn.forEach(function (n) {
        var it = div('nv-item nv-auto');
        it.appendChild(div('nv-item-h', [badge(n.cat, 'cat'), impBadge(n.impact), n.sens !== 'à lire' ? badge(n.sens + ' ?', 'ov-adj ' + tone(n.sens)) : badge('sens : à lire', 'lo'), el('span', 'nv-date', frDate(n.date))]));
        it.appendChild(div('nv-t', [link(n.title, n.url)]));
        if (n.publisher) it.appendChild(el('div', 'sa-item-m', n.publisher));
        nodes.push(it);
      });
      nodes.push(el('p', 'sa-note', 'Catégorie, impact habituel et sens sont devinés automatiquement d’après les mots du titre (souvent en anglais) : ouvrez l’article avant d’en tirer une conclusion. Pour une vraie explication, utilisez le bouton de l’agent.'));
    }
    if (!nodes.length) nodes.push(el('p', 'sa-note', 'Pas de nouvelles relevées : cliquez sur « Actualiser ».'));
    box.replaceChildren.apply(box, nodes);
  });
})();
