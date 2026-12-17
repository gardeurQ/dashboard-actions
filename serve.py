"""Serveur local du dashboard : il affiche la page et fait marcher les boutons Actualiser, Ajouter, Supprimer et Rapport.
Usage : python3 serve.py   (ou ./start.sh)   puis ouvrir http://localhost:8765 — Ctrl+C pour l'arrêter.
Le serveur n'écoute que sur cet ordinateur (127.0.0.1) : personne d'autre ne peut l'utiliser.
Il ne fait rien tout seul : il agit seulement quand vous cliquez sur un bouton."""
import json, os, re, shutil, subprocess, sys, threading, time, urllib.parse, urllib.request, uuid, webbrowser
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler

ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(ROOT, "tools"))
CONF = json.load(open(os.path.join(ROOT, "config.json"), encoding="utf-8")) if os.path.exists(os.path.join(ROOT, "config.json")) else {}
PORT = int(os.environ.get("DASH_PORT") or CONF.get("port") or 8765)
LOCK = threading.Lock()   # une seule opération à la fois (elles écrivent toutes dans les mêmes fichiers)
JOBS_LOCK = threading.Lock()   # protège JOBS : le serveur traite les requêtes en parallèle
TYPES = {".html": "text/html; charset=utf-8", ".js": "text/javascript; charset=utf-8", ".css": "text/css; charset=utf-8",
         ".json": "application/json; charset=utf-8", ".md": "text/markdown; charset=utf-8", ".png": "image/png", ".svg": "image/svg+xml"}
TICKER_RE = re.compile(r"^[A-Z0-9]{1,8}$")


def run(*args, timeout=300):
    """Lance un outil du dossier tools/ (ou update.py) et renvoie (code, texte affiché)."""
    cmd = [sys.executable] + [os.path.join(ROOT, a) if i == 0 else a for i, a in enumerate(args)]
    try:
        env = dict(os.environ, PYTHONUTF8="1", PYTHONIOENCODING="utf-8")
        r = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True, timeout=timeout, encoding="utf-8", errors="replace", env=env)
    except subprocess.TimeoutExpired:
        return 1, "L'opération a pris trop de temps (Yahoo Finance ne répond pas ?)."
    return r.returncode, (r.stdout + ("\n" + r.stderr if r.stderr.strip() else "")).strip()


# ------------------------------------------------------------------ tâches longues (agent OpenClaw, synthèse IA)
JOBS = {}
PROMPTS = {
    "estimations": ("Applique la compétence estimations-action du dashboard pour la valeur {T} ({name}) : actualise le consensus "
                    "avec tools/refresh.py, cherche sur internet 4 à 8 avis publiés récents (banques, fonds, presse, analystes) avec leur argument "
                    "principal, enregistre-les dans estimations/{T}.txt au format prévu, puis lance update.py. Réponds en français avec ta synthèse habituelle."),
    "analyse": ("Applique la compétence analyse-action du dashboard pour la valeur {T} ({name}) : lis ses chiffres avec tools/show.py, "
                "cherche et lis les sources sur internet (dernier communiqué de résultats, site investisseurs, deux concurrents, presse), rédige "
                "analyses/{T}.json en suivant analyses/MODELE.json, vérifie-le avec tools/analyse_import.py {T}, corrige les erreurs, puis lance update.py. "
                "Réponds en français avec un résumé de l'analyse."),
    "nouvelles": ("Applique la compétence nouvelles-action du dashboard pour la valeur {T} ({name}) : lis tools/show.py {T} et la valeur {T} "
                  "dans data/nouvelles.json, cherche et lis sur internet les nouvelles des 30 derniers jours et ce que les analystes attendent des "
                  "prochains rendez-vous, écris nouvelles/{T}.json en suivant nouvelles/MODELE.json, vérifie-le avec tools/nouvelles_import.py {T}, "
                  "corrige les erreurs, puis lance update.py. Réponds en français avec le résumé et le prochain rendez-vous."),
    "conclusion": ("Applique la compétence conclusion-action du dashboard pour la valeur {T} ({name}) : lis la valeur {T} dans data/recap.json, "
                   "vérifie sur internet les nouvelles et risques récents, écris la conclusion dans recap_ai/{T}.md au format prévu, puis lance update.py. "
                   "Réponds en français avec un résumé de ta conclusion."),
}


def company_name(t):
    """Nom de la société lu dans les données du dashboard : le texte envoyé par la page n'entre jamais dans le message à l'agent."""
    try:
        with open(os.path.join(ROOT, "data", "companies.json"), encoding="utf-8") as f:
            return next((c["name"] for c in json.load(f) if c["ticker"] == t), None)
    except (OSError, ValueError):
        return None


def openclaw_cmd():
    exe = shutil.which("openclaw")
    return exe


def job_runner(jid, kind, t, name):
    J = JOBS[jid]
    def log(x): J["log"] = (J["log"] + "\n" + x).strip()[-20000:]
    with LOCK:
        try:
            if kind == "conclusion_ia":
                code, out = run("tools/recap_ai.py", t, timeout=400); log(out)
                if code != 0: raise RuntimeError("la synthèse par l'IA locale a échoué")
            else:
                exe = openclaw_cmd()
                if not exe: raise RuntimeError("OpenClaw est introuvable sur cet ordinateur (commande « openclaw »).")
                msg = PROMPTS[kind].format(T=t, name=name)
                cmd = [exe, "agent", "--agent", CONF.get("agent_id") or "dashboard", "--message", msg, "--timeout", str(CONF.get("agent_timeout") or 900)]
                env = dict(os.environ, PYTHONUTF8="1", PYTHONIOENCODING="utf-8")
                r = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True, encoding="utf-8", errors="replace", env=env,
                                   timeout=(CONF.get("agent_timeout") or 900) + 120)
                J["result"] = r.stdout.strip()
                if r.stderr.strip(): log(r.stderr.strip()[-3000:])
                if r.returncode != 0 and not J["result"]: raise RuntimeError("l'agent n'a pas répondu (voir le détail).")
            code, out = run("update.py"); log(out)
            J["status"] = "done"
        except subprocess.TimeoutExpired:
            J["status"] = "error"; log("Temps dépassé : l'agent n'a pas fini à temps.")
        except Exception as e:
            J["status"] = "error"; log(f"Erreur : {e}")
        J["ended"] = time.time()


def status():
    out = {"server": True, "yfinance": False, "ollama": False, "model": CONF.get("ollama_model"), "openclaw": bool(openclaw_cmd())}
    import importlib.util
    out["yfinance"] = importlib.util.find_spec("yfinance") is not None
    try:
        with urllib.request.urlopen((CONF.get("ollama_url") or "http://127.0.0.1:11434") + "/api/tags", timeout=2) as r:
            names = [m.get("name", "") for m in json.load(r).get("models", [])]
            out["ollama"] = True
            out["model_ok"] = any(n.split(":")[0] == str(out["model"]).split(":")[0] for n in names)
    except Exception:
        pass
    return out


class H(BaseHTTPRequestHandler):
    server_version = "DashboardLocal/1.0"

    def log_message(self, fmt, *a):
        if "/api/" in (a[0] if a else ""): sys.stderr.write("  " + (fmt % a) + "\n")

    def send(self, code, body, ctype="application/json; charset=utf-8"):
        b = body if isinstance(body, bytes) else (json.dumps(body, ensure_ascii=False) if not isinstance(body, str) else body).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", ctype); self.send_header("Content-Length", str(len(b)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers(); self.wfile.write(b)

    # --------------------------------------------------------------- fichiers de la page
    def do_GET(self):
        u = urllib.parse.urlparse(self.path); path = urllib.parse.unquote(u.path)
        if path == "/api/status": return self.send(200, status())
        if path == "/api/search":
            q = (urllib.parse.parse_qs(u.query).get("q") or [""])[0].strip()
            if not q: return self.send(400, {"ok": False, "error": "Tapez un nom de société ou un symbole."})
            from live_fetch import search, FetchError
            try:
                return self.send(200, {"ok": True, "results": search(q)})
            except FetchError as e:
                return self.send(200, {"ok": False, "error": str(e)})
        if path == "/api/job":
            jid = (urllib.parse.parse_qs(u.query).get("id") or [""])[0]
            J = JOBS.get(jid)
            if not J: return self.send(404, {"ok": False, "error": "Tâche inconnue."})
            return self.send(200, {"ok": True, "status": J["status"], "elapsed": round((J.get("ended") or time.time()) - J["started"]),
                                   "log": J["log"], "result": J.get("result", "")})
        if path in ("/", ""): path = "/dashboard.html"
        rel = os.path.normpath(path.lstrip("/"))
        allowed = rel in ("dashboard.html", "data.js") or rel.startswith(("page" + os.sep, "reports" + os.sep))
        full = os.path.join(ROOT, rel)
        if not allowed or ".." in rel or not os.path.isfile(full): return self.send(404, "Introuvable", "text/plain; charset=utf-8")
        self.send(200, open(full, "rb").read(), TYPES.get(os.path.splitext(full)[1], "application/octet-stream"))

    # --------------------------------------------------------------- actions des boutons
    def do_POST(self):
        if self.headers.get("Origin") not in (None, f"http://localhost:{PORT}", f"http://127.0.0.1:{PORT}"):
            return self.send(403, {"ok": False, "error": "Requête refusée (origine inconnue)."})
        try:
            n = int(self.headers.get("Content-Length") or 0)
            req = json.loads(self.rfile.read(n) or b"{}")
        except ValueError:
            return self.send(400, {"ok": False, "error": "Requête illisible."})
        path = urllib.parse.urlparse(self.path).path
        t = str(req.get("ticker") or "").upper()
        if path == "/api/job":
            kind = str(req.get("kind") or "")
            if kind not in ("estimations", "conclusion", "conclusion_ia", "analyse", "nouvelles") or not TICKER_RE.match(t):
                return self.send(400, {"ok": False, "error": "Demande invalide."})
            name = company_name(t)
            if not name:
                return self.send(404, {"ok": False, "error": "Valeur inconnue."})
            with JOBS_LOCK:
                if any(J["status"] == "running" for J in JOBS.values()):
                    return self.send(409, {"ok": False, "error": "Une autre tâche est déjà en cours : attendez qu'elle finisse."})
                jid = uuid.uuid4().hex[:12]
                JOBS[jid] = {"status": "running", "started": time.time(), "log": "", "kind": kind, "ticker": t}
            threading.Thread(target=job_runner, args=(jid, kind, t, name), daemon=True).start()
            return self.send(200, {"ok": True, "id": jid})
        if path in ("/api/refresh", "/api/remove", "/api/report") and not TICKER_RE.match(t):
            return self.send(400, {"ok": False, "error": "Code de valeur invalide."})
        if not LOCK.acquire(blocking=False):
            return self.send(409, {"ok": False, "error": "Une autre opération est en cours : patientez quelques secondes."})
        try:
            if path == "/api/refresh":
                code, log = run("tools/refresh.py", t)
                return self.send(200, {"ok": code == 0, "log": log})
            if path == "/api/remove":
                code, log = run("tools/remove_ticker.py", t)
                if code == 0:
                    c2, l2 = run("update.py"); log += "\n" + l2
                return self.send(200, {"ok": code == 0, "log": log})
            if path == "/api/add":
                sym = str(req.get("symbol") or "").strip().upper()
                if not re.match(r"^[A-Z0-9.\-=^]{1,20}$", sym): return self.send(400, {"ok": False, "error": "Symbole Yahoo invalide."})
                args = ["tools/add_live.py", sym] + ([str(req["code"]).upper()] if req.get("code") else [])
                code, log = run(*args)
                m = re.search(r"sous le code ([A-Z0-9]+)", log)
                return self.send(200, {"ok": code == 0 and bool(m), "ticker": m.group(1) if m else None, "log": log})
            if path == "/api/report":
                log = ""
                if req.get("refresh", True):
                    code, log = run("tools/refresh.py", t)
                    if code != 0: log += "\n→ Rapport fait avec les dernières données disponibles hors ligne."
                code, l2 = run("tools/report.py", t, "--html")
                log = (log + "\n" + l2).strip()
                m = re.search(r"Rapport HTML : .*?(RAPPORT_[A-Z0-9]+_[0-9-]+\.html)", l2)
                return self.send(200, {"ok": code == 0 and bool(m), "url": "/reports/" + m.group(1) if m else None, "log": log})
            return self.send(404, {"ok": False, "error": "Action inconnue."})
        finally:
            LOCK.release()


def main():
    print("Démarrage du dashboard…", flush=True)
    from common import use_venv
    use_venv()
    import defaults
    defaults.ensure()
    print("Mise à jour des données du dashboard…", flush=True)
    code, out = run("update.py")
    if code != 0: print(out)
    try:
        srv = ThreadingHTTPServer(("127.0.0.1", PORT), H)
    except OSError:
        sys.exit(f"Le port {PORT} est déjà pris : le serveur tourne peut-être déjà (ouvrez http://localhost:{PORT}), "
                 f"ou changez \"port\" dans config.json.")
    url = f"http://localhost:{PORT}"
    st = status()
    print(f"Dashboard prêt : {url}   (laissez cette fenêtre ouverte ; Ctrl+C pour arrêter)", flush=True)
    if not st["yfinance"]: print("  ⚠ yfinance n'est pas installé : le bouton Actualiser ne marchera pas. Lancez install.sh.")
    if not st["ollama"]: print("  · Ollama ne répond pas : la synthèse des rapports sera faite sans IA (règles fixes).")
    elif not st.get("model_ok"): print(f"  · Le modèle {st['model']} n'est pas installé dans Ollama (ollama pull {st['model']}) : synthèse sans IA.")
    if "--sans-navigateur" not in sys.argv:
        threading.Timer(0.8, lambda: webbrowser.open(url)).start()
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        print("\nServeur arrêté.")


if __name__ == "__main__":
    main()
