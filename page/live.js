/* Boutons Actualiser / Ajouter / Supprimer / Rapport, agenda et nouvelles.
   Les boutons parlent au serveur local (serve.py) ; sans lui, la page reste consultable mais les boutons sont inactifs. */
(function () {
  var SA = window.SA;
  var MOIS = ['janv.', 'févr.', 'mars', 'avr.', 'mai', 'juin', 'juil.', 'août', 'sept.', 'oct.', 'nov.', 'déc.'];
  function frDate(s) { if (!s) return '—'; var p = String(s).slice(0, 10).split('-'); return (+p[2]) + ' ' + MOIS[+p[1] - 1] + ' ' + p[0]; }
  function today() { var d = new Date(); return d.getFullYear() + '-' + String(d.getMonth() + 1).padStart(2, '0') + '-' + String(d.getDate()).padStart(2, '0'); }
  function inDays(s) { return Math.round((Date.parse(String(s).slice(0, 10)) - Date.parse(today())) / 864e5); }

  // ------------------------------------------------------------------ agenda, nouvelles, prochaine date
  dash.draw('agenda', function (el) {
    var rows = (SA.mine('events') || []).slice().sort(function (a, b) { return a.date < b.date ? -1 : 1; });
    if (!rows.length) {
      el.replaceChildren(SA.el('p', 'sa-note', 'Aucune date connue. Cliquez sur « Actualiser » pour relever les dates sur internet, ou ajoutez-les dans le fichier agenda.'));
      return;
    }
    el.replaceChildren.apply(el, rows.map(function (r) {
      var box = SA.el('div', 'sa-ev'), d = SA.el('div', 'sa-ev-d', frDate(r.date)), n = inDays(r.date);
      d.appendChild(document.createElement('br'));
      d.appendChild(SA.el('span', 'sa-ev-in', n === 0 ? "aujourd'hui" : n === 1 ? 'demain' : 'dans ' + n + ' jours'));
      box.appendChild(d);
      box.appendChild(SA.el('div', 'sa-ev-t', r.event + (+r.estimated ? ' (estimation)' : '')));
      box.appendChild(SA.el('div', 'sa-ev-s', 'Source : ' + r.source));
      return box;
    }));
  });
  dash.draw('news', function (el) {
    var rows = SA.mine('news') || [];
    if (!rows.length) { el.replaceChildren(SA.el('p', 'sa-note', 'Pas de nouvelles relevées : cliquez sur « Actualiser ».')); return; }
    el.replaceChildren.apply(el, rows.map(function (r) {
      var item = SA.el('div', 'sa-item sa-news'), t = SA.el('div', 'sa-item-t');
      if (r.url) { var a = SA.el('a', '', r.title); a.href = r.url; a.target = '_blank'; a.rel = 'noopener noreferrer'; t.appendChild(a); }
      else t.textContent = r.title;
      item.appendChild(t);
      item.appendChild(SA.el('div', 'sa-item-m', [frDate(r.date), r.publisher].filter(Boolean).join(' · ')));
      return item;
    }));
  });
  dash.draw('nextdate', function (el) {
    var r = (SA.mine('events') || []).slice().sort(function (a, b) { return a.date < b.date ? -1 : 1; })[0];
    el.style.display = r ? '' : 'none';
    if (r) el.textContent = 'Prochaine date : ' + frDate(r.date) + ' — ' + r.event.split(',')[0].replace(' (date ex-dividende)', '');
  });

  dash.draw('alertchip', function (b) {
    var al = SA.mine('alerts') || [], att = al.filter(function (a) { return a.level === 'attention'; });
    b.style.display = al.length ? '' : 'none';
    b.className = 'sa-chip sa-alert ' + (att.length ? 'att' : 'inf');
    b.textContent = att.length ? '⚠ ' + att.length + ' point' + (att.length > 1 ? 's' : '') + ' à vérifier' : 'ℹ ' + al.length + ' remarque' + (al.length > 1 ? 's' : '') + ' sur les données';
    b.onclick = function () {
      var nodes = [SA.el('p', '', 'Contrôle automatique des chiffres de cette action : ce qui ressemble à une donnée douteuse ou incomplète (pas les mauvaises nouvelles, déjà affichées ailleurs).')];
      [['attention', 'À vérifier'], ['info', 'Pour information']].forEach(function (lv) {
        var xs = al.filter(function (a) { return a.level === lv[0]; });
        if (!xs.length) return;
        nodes.push(SA.el('h3', '', lv[1]));
        xs.forEach(function (a) { var d = SA.el('div', 'sa-al'); d.appendChild(SA.el('b', '', (lv[0] === 'attention' ? '⚠ ' : '') + a.what)); d.appendChild(SA.el('span', '', a.message)); nodes.push(d); });
      });
      nodes.push(SA.el('p', 'sa-note', 'Si un point vous paraît être une vraie erreur, demandez /maj-action à l\u2019agent pour qu\u2019il vérifie la donnée à la source.'));
      open('Contrôle des données — ' + SA.company().name, nodes);
    };
  });

  dash.draw('analysis-cta', function (box) {
    var co = SA.company(), rows = SA.mine('analysis') || [];
    var has = rows.some(function (r) { return r.section === 'thesis' && r.status !== 'Automatique'; });
    var go = SA.el('button', 'sa-btn sa-btn-main', has ? '⟳ Mettre à jour l\u2019analyse (agent)' : 'Faire rédiger l\u2019analyse par l\u2019agent'); go.type = 'button';
    go.onclick = function () { window.SAJob('analyse', 'Analyse de la société', 'L\u2019agent lit les résultats, le site investisseurs et la presse, puis rédige la thèse, les risques, les catalyseurs et l\u2019avantage concurrentiel… (souvent 5 à 15 minutes avec un modèle local)'); };
    var txt = SA.el('div');
    if (has) {
      txt.appendChild(SA.el('span', '', co.analysis_date ? 'Analyse rédigée par l\u2019agent le ' + co.analysis_date + '.' : 'Analyse de la fiche d\u2019origine (' + (co.as_of || 'mi-novembre 2026') + ').'));
      txt.appendChild(SA.el('p', '', 'Le bouton « Actualiser » met à jour les chiffres, pas ces textes. Pour les réécrire après une publication, utilisez ce bouton.'));
      box.className = 'sa-cta';
    } else {
      txt.appendChild(SA.el('b', '', 'Cette fiche n\u2019a pas encore d\u2019analyse écrite.'));
      txt.appendChild(SA.el('p', '', 'Elle a été créée depuis la page : les chiffres viennent d\u2019internet, mais la thèse, les risques, les catalyseurs et l\u2019avantage concurrentiel doivent être rédigés. « Actualiser » ne le fait pas : c\u2019est le travail de l\u2019agent, qui cherche et lit les sources.'));
      box.className = 'sa-cta empty';
    }
    box.replaceChildren(txt, go);
  });

  // ------------------------------------------------------------------ fenêtre de dialogue
  var dlg = document.getElementById('sa-modal'), title = document.getElementById('sa-modal-t'), body = document.getElementById('sa-modal-b');
  var busy = false;
  document.getElementById('sa-modal-x').onclick = function () { if (!busy) dlg.close(); };
  dlg.addEventListener('cancel', function (e) { if (busy) e.preventDefault(); });
  function open(t, nodes) { title.textContent = t; body.replaceChildren.apply(body, nodes); if (!dlg.open) dlg.showModal(); }
  function p(text, cls) { return SA.el('p', cls || '', text); }
  function wait(text) { var x = p(''); x.appendChild(SA.el('span', 'sa-spin')); x.appendChild(document.createTextNode(text)); return x; }
  function logBox(text) { return SA.el('pre', 'sa-log', text || ''); }
  function btn(text, cls, fn) { var b = SA.el('button', 'sa-btn ' + (cls || ''), text); b.type = 'button'; b.onclick = fn; return b; }
  function reloadOn(ticker) {
    var tab = (document.querySelector('.sa-tab[aria-selected="true"]') || {}).getAttribute ? document.querySelector('.sa-tab[aria-selected="true"]').getAttribute('data-tab') : '';
    try { sessionStorage.setItem('sa-tab', tab); } catch (e) {}
    location.hash = 'ticker=' + encodeURIComponent(ticker || '');
    location.reload();
  }
  try { var keep = sessionStorage.getItem('sa-tab'); if (keep && SA.show) { sessionStorage.removeItem('sa-tab'); SA.show(keep, false); } } catch (e) {}

  var online = /^https?:$/.test(location.protocol);
  function api(path, data) {
    var opt = data === undefined ? {} : { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(data) };
    return fetch(path, opt).then(function (r) { return r.json(); });
  }
  function serverDown() {
    open('Serveur local non démarré', [
      p('Les boutons ont besoin du petit serveur du dashboard, qui télécharge les données sur internet.'),
      p('Lancez-le dans un terminal, depuis le dossier du dashboard : ./start.sh (Windows : start.bat), puis ouvrez http://localhost:8765.'),
      p('Sans le serveur, la page reste consultable avec les dernières données enregistrées.', 'sa-note')]);
  }
  function guard(fn) { return function () { if (!online) return serverDown(); fn(); }; }
  function fail(t, res) {
    busy = false;
    open(t, [p(res && res.error ? res.error : "L'opération n'a pas abouti. Détail :"), logBox(res && res.log)]);
  }

  // ------------------------------------------------------------------ Actualiser
  var bRefresh = document.getElementById('sa-refresh');
  bRefresh.onclick = guard(function () {
    var co = SA.company(), t = co.ticker;
    busy = true; bRefresh.disabled = true;
    open('Actualisation de ' + co.name, [wait('Téléchargement des cours, des chiffres, des dates et des nouvelles… (10 à 40 secondes)')]);
    api('/api/refresh', { ticker: t }).then(function (res) {
      busy = false; bRefresh.disabled = false;
      if (!res.ok) return fail('Actualisation de ' + co.name, res);
      open('Actualisation de ' + co.name, [p('Données à jour. La page va se recharger.'), logBox(res.log)]);
      setTimeout(function () { reloadOn(t); }, 1200);
    }).catch(function () { busy = false; bRefresh.disabled = false; serverDown(); });
  });

  // ------------------------------------------------------------------ Ajouter
  document.getElementById('sa-add').onclick = guard(function () {
    var input = SA.el('input', 'sa-input'); input.placeholder = 'Nom ou symbole : Thales, L’Oréal, HO.PA, AAPL…';
    var res = SA.el('div', 'sa-results'), go;
    function choose(sym, name) {
      busy = true;
      open('Ajout de ' + name, [wait('Création de la fiche à partir des données de Yahoo Finance… (10 à 40 secondes)')]);
      api('/api/add', { symbol: sym }).then(function (r) {
        busy = false;
        if (!r.ok) return fail('Ajout de ' + name, r);
        open('Ajout de ' + name, [p('Fiche créée sous le code ' + r.ticker + '. Les chiffres viennent de Yahoo Finance ; la thèse et les risques restent à rédiger avec l’agent (/maj-action).'), logBox(r.log)]);
        setTimeout(function () { reloadOn(r.ticker); }, 1800);
      }).catch(function () { busy = false; serverDown(); });
    }
    function search() {
      var q = input.value.trim(); if (!q) return;
      res.replaceChildren(wait('Recherche…'));
      api('/api/search?q=' + encodeURIComponent(q)).then(function (r) {
        var items = (r.results || []).map(function (x) {
          return btn(x.name + ' — ' + x.symbol + (x.exchange ? ' (' + x.exchange + ')' : ''), 'sa-result', function () { choose(x.symbol, x.name); });
        });
        if (/^[A-Za-z0-9.\-]{1,15}$/.test(q)) items.push(btn('Utiliser directement le symbole « ' + q.toUpperCase() + ' »', 'sa-result', function () { choose(q.toUpperCase(), q.toUpperCase()); }));
        if (!r.ok && !items.length) return res.replaceChildren(p(r.error || 'Recherche impossible.'));
        res.replaceChildren.apply(res, items.length ? items : [p('Aucun résultat. Essayez le symbole Yahoo (ex. HO.PA pour Thales).')]);
      }).catch(function () { serverDown(); });
    }
    input.addEventListener('keydown', function (e) { if (e.key === 'Enter') search(); });
    go = btn('Chercher', 'sa-btn-main', search);
    var row = SA.el('div'); row.style.display = 'flex'; row.style.gap = '8px'; row.style.flexWrap = 'wrap'; row.appendChild(input); row.appendChild(go);
    open('Ajouter une action', [p('Tapez le nom de la société ou son symbole Yahoo Finance, puis choisissez la bonne cotation (de préférence la place principale, dans sa devise).'), row, res,
      p('Suffixes Yahoo : .PA Paris, .AS Amsterdam, .BR Bruxelles, .DE Francfort, .MI Milan, .MC Madrid, .L Londres, .SW Zurich, .WA Varsovie ; aucun pour les États-Unis.', 'sa-note')]);
    setTimeout(function () { input.focus(); }, 50);
  });

  // ------------------------------------------------------------------ Supprimer
  document.getElementById('sa-remove').onclick = guard(function () {
    var co = SA.company();
    open('Supprimer ' + co.name + ' ?', [
      p(co.name + ' (' + co.ticker + ') sera retirée du dashboard. Sa fiche est archivée dans le dossier archive/, pas effacée : elle peut être remise plus tard.'),
      btn('Oui, retirer ' + co.name, 'sa-btn-main', function () {
        busy = true;
        open('Suppression de ' + co.name, [wait('Retrait et reconstruction du dashboard…')]);
        api('/api/remove', { ticker: co.ticker }).then(function (r) {
          busy = false;
          if (!r.ok) return fail('Suppression de ' + co.name, r);
          var other = (SA.ok('companies') || []).filter(function (c) { return c.ticker !== co.ticker; })[0];
          open('Suppression de ' + co.name, [p('C’est fait. La page va se recharger.'), logBox(r.log)]);
          setTimeout(function () { reloadOn(other ? other.ticker : ''); }, 1200);
        }).catch(function () { busy = false; serverDown(); });
      }), document.createTextNode(' '), btn('Annuler', '', function () { dlg.close(); })]);
  });

  // ------------------------------------------------------------------ Rapport à jour
  var bRep = document.getElementById('sa-report');
  bRep.onclick = guard(function () {
    var co = SA.company();
    busy = true; bRep.disabled = true;
    open('Rapport : ' + co.name, [wait('Actualisation des données, calcul des notes et rédaction de la synthèse… (jusqu’à 2 minutes avec l’IA locale)')]);
    api('/api/report', { ticker: co.ticker, refresh: true }).then(function (r) {
      busy = false; bRep.disabled = false;
      if (!r.ok) return fail('Rapport : ' + co.name, r);
      var fr = SA.el('iframe', 'sa-frame'); fr.src = r.url; fr.title = 'Rapport ' + co.name;
      var link = SA.el('a', '', 'Ouvrir le rapport dans un nouvel onglet'); link.href = r.url; link.target = '_blank'; link.style.color = 'var(--sa-gold)';
      var refreshBtn = btn('Recharger la page avec les données à jour', '', function () { reloadOn(co.ticker); });
      var bar = SA.el('p'); bar.appendChild(link); bar.appendChild(document.createTextNode('  ')); bar.appendChild(refreshBtn);
      open('Rapport : ' + co.name, [bar, fr]);
    }).catch(function () { busy = false; bRep.disabled = false; serverDown(); });
  });

  // ------------------------------------------------------------------ tâches longues (agent, IA) : fenêtre de suivi
  function mdToNodes(md) {   // rendu simple du Markdown renvoyé par l'agent
    var box = SA.el('div', 'sa-md');
    String(md || '').split(/\n{2,}/).forEach(function (blk) {
      blk = blk.trim(); if (!blk) return;
      var m = blk.match(/^(#{1,4})\s+(.*)$/);
      if (m && blk.indexOf('\n') < 0) { box.appendChild(SA.el('h3', '', m[2])); return; }
      var lines = blk.split('\n');
      if (lines.every(function (l) { return /^\s*[-*•]\s+/.test(l) || /^\s*\d+\.\s+/.test(l); })) {
        var ul = SA.el('ul'); lines.forEach(function (l) { ul.appendChild(SA.el('li', '', l.replace(/^\s*([-*•]|\d+\.)\s+/, '').replace(/\*\*/g, ''))); }); box.appendChild(ul); return;
      }
      if (lines[0].indexOf('|') === 0) { box.appendChild(SA.el('pre', 'sa-log', blk)); return; }
      lines.forEach(function (l) { var h = l.match(/^(#{1,4})\s+(.*)$/); box.appendChild(h ? SA.el('h3', '', h[2]) : SA.el('p', '', l.replace(/\*\*/g, '').replace(/^\*(.*)\*$/, '$1'))); });
    });
    return box;
  }
  window.SAmd = mdToNodes;
  window.SAJob = function (kind, title, intro) {
    if (!online) return serverDown();
    var co = SA.company(), t0 = Date.now(), timer;
    busy = true;
    var line = wait(intro || 'Travail en cours…'), clock = p('', 'sa-note');
    open(title + ' — ' + co.name, [line, clock, p('Vous pouvez laisser cette fenêtre ouverte. Fermer la page n\u2019arrête pas le travail.', 'sa-note')]);
    api('/api/job', { kind: kind, ticker: co.ticker, name: co.name }).then(function (r) {
      if (!r.ok) { busy = false; return fail(title, r); }
      timer = setInterval(function () {
        api('/api/job?id=' + r.id).then(function (j) {
          var s = j.elapsed || Math.round((Date.now() - t0) / 1000);
          clock.textContent = 'Temps écoulé : ' + Math.floor(s / 60) + ' min ' + String(s % 60).padStart(2, '0') + ' s';
          if (j.status === 'running') return;
          clearInterval(timer); busy = false;
          if (j.status === 'error') return open(title + ' — ' + co.name, [p("Le travail n\u2019a pas abouti."), logBox(j.log)]);
          var nodes = [p('Terminé. Les données de la page ont été mises à jour.')];
          if (j.result) nodes.push(mdToNodes(j.result));
          nodes.push(btn('Recharger la page', 'sa-btn-main', function () { reloadOn(co.ticker); }));
          var det = SA.el('details'); det.appendChild(SA.el('summary', '', 'Détail technique')); det.appendChild(logBox(j.log)); nodes.push(det);
          open(title + ' — ' + co.name, nodes);
        }).catch(function () {});
      }, 3000);
    }).catch(function () { busy = false; serverDown(); });
  };

  // ------------------------------------------------------------------ page ouverte sans serveur
  if (!online) {
    document.getElementById('sa-offline').hidden = false;
  } else {
    api('/api/status').then(function (s) {
      if (!s.yfinance) {
        var o = document.getElementById('sa-offline'); o.hidden = false;
        o.textContent = 'La bibliothèque yfinance n’est pas installée : lancez install.sh pour que « Actualiser » fonctionne.';
      }
    }).catch(function () { online = false; document.getElementById('sa-offline').hidden = false; });
  }
})();
