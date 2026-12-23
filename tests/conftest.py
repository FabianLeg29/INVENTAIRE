"""Prépare un faux Firebase local (« émulateur ») : les tests ne touchent jamais au vrai projet."""
import json
import os
import signal
import subprocess
import time
import urllib.error
import urllib.request
from pathlib import Path

import pytest
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
APP = (ROOT / "index.html").as_uri()
PROJET = "demo-inventaire"
AUTH = "http://127.0.0.1:9099"
BASE = f"http://127.0.0.1:8080/v1/projects/{PROJET}/databases/(default)/documents"
DOMAINE = "inventaire-leg.firebaseapp.com"
MDP = "secret-test"

COMPTES = {
    "fab@exemple.fr": {"name": "Fab", "role": "admin", "email": "fab@exemple.fr"},
    "resp@exemple.fr": {"name": "Resp", "role": "responsable", "email": "resp@exemple.fr"},
    "marie": {"name": "Marie", "role": "compteur", "login": "marie", "zones": ["B1A", "B1K"]},
    "julien": {"name": "Julien", "role": "compteur", "login": "julien", "zones": ["LP1", "CE1"]},
    "earl.exemple": {"name": "EARL Exemple", "role": "producteur", "login": "earl.exemple",
                     "societe": "EARL Exemple", "zones": ["PR1"], "arts": [20, 23]},
    "parti": {"name": "Parti", "role": "compteur", "login": "parti", "actif": False},
}


def appel(url, data=None, jeton="owner", method=None):
    """Requête à l'émulateur ; renvoie (code, contenu). jeton=None : visiteur non connecté."""
    req = urllib.request.Request(url, method=method or ("POST" if data is not None else "GET"),
                                 data=None if data is None else json.dumps(data).encode())
    req.add_header("Content-Type", "application/json")
    if jeton:
        req.add_header("Authorization", "Bearer " + jeton)
    try:
        with urllib.request.urlopen(req, timeout=20) as r:
            return r.status, json.loads(r.read() or b"{}")
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode()


def valeur(v):
    if isinstance(v, bool):
        return {"booleanValue": v}
    if isinstance(v, int):
        return {"integerValue": str(v)}
    if isinstance(v, list):
        return {"arrayValue": {"values": [valeur(x) for x in v]}}
    return {"stringValue": v}


def champs(d):
    return {"fields": {k: valeur(v) for k, v in d.items()}}


def adresse(ident):
    return ident if "@" in ident else f"{ident}@{DOMAINE}"


@pytest.fixture(scope="session")
def emulateur():
    env = {**os.environ, "no_proxy": "127.0.0.1,localhost", "NO_PROXY": "127.0.0.1,localhost"}
    journal = open(ROOT / "emulateur-debug.log", "w")
    p = subprocess.Popen(["npx", "firebase", "emulators:start", "--project", PROJET, "--only", "auth,firestore"],
                         cwd=ROOT, env=env, stdout=journal, stderr=subprocess.STDOUT, start_new_session=True)
    try:
        for _ in range(120):
            if p.poll() is not None or "All emulators ready" in (ROOT / "emulateur-debug.log").read_text():
                break
            time.sleep(0.5)
        else:
            raise RuntimeError("L'émulateur Firebase ne démarre pas, voir emulateur-debug.log")
        assert p.poll() is None, (ROOT / "emulateur-debug.log").read_text()
        yield
    finally:
        if p.poll() is None:
            os.killpg(p.pid, signal.SIGINT)
            p.wait(timeout=30)
        journal.close()


@pytest.fixture
def comptes(emulateur):
    """Remet les comptes de test à zéro ; renvoie {identifiant: (uid, jeton)}."""
    appel(f"{AUTH}/emulator/v1/projects/{PROJET}/accounts", method="DELETE")
    appel(BASE.replace("/v1/", "/emulator/v1/"), method="DELETE")
    out = {}
    for ident, profil in COMPTES.items():
        code, r = appel(f"{AUTH}/identitytoolkit.googleapis.com/v1/accounts:signUp?key=x",
                        {"email": adresse(ident), "password": MDP, "returnSecureToken": True}, jeton=None)
        assert code == 200, r
        out[ident] = (r["localId"], r["idToken"])
        code, x = appel(f"{BASE}/users/{r['localId']}", champs({"actif": True, **profil}), method="PATCH")
        assert code == 200, x
    return out


@pytest.fixture(scope="session")
def browser():
    with sync_playwright() as p:
        b = p.chromium.launch(executable_path=os.environ.get("CHROMIUM") or None)
        yield b
        b.close()


COLS = ("articles", "conds", "zones", "plans", "photos", "prix", "reglages")
DEPART = []  # copie des réglages de départ, remise en place avant chaque test


def documents(col):
    out, suite = [], ""
    while True:
        code, r = appel(f"{BASE}/{col}?pageSize=300&pageToken={suite}")
        assert code == 200, r
        out += [{"name": d["name"], "fields": d.get("fields", {})} for d in r.get("documents", [])]
        suite = r.get("nextPageToken")
        if not suite:
            return out


@pytest.fixture
def reglages(ouvrir_vide):
    """Base avec les réglages de départ (créés une fois par l'application, puis recopiés)."""
    if not DEPART:
        pg = ouvrir_vide()
        essai(pg, "fab@exemple.fr")
        pg.click("[data-act=regDepart]")
        pg.wait_for_function("S.reg === 'ok'", timeout=30000)
        pg.click("[data-act=logout]")
        pg.wait_for_selector("#lg-id")
        DEPART.extend(d for c in COLS for d in documents(c))
        return
    for i in range(0, len(DEPART), 200):
        code, r = appel(BASE + ":commit", {"writes": [{"update": d} for d in DEPART[i:i + 200]]})
        assert code == 200, r


@pytest.fixture
def ouvrir(ouvrir_vide, reglages):
    return ouvrir_vide


@pytest.fixture
def ouvrir_vide(browser, comptes):
    """ouvrir(largeur, hauteur) → page de l'application, dans une session neuve."""
    ctxs = []

    def _ouvrir(w=1280, h=860):
        ctx = browser.new_context(viewport={"width": w, "height": h})
        ctx.set_default_timeout(10000)
        ctx.add_init_script("window.INV_EMULATEUR = true")
        # Aucun accès à internet : Firebase vient de node_modules, le reste est coupé.
        ctx.route(lambda u: not u.startswith(("file:", "data:", "blob:", "http://127.0.0.1")), lambda r: r.abort())
        ctx.route("https://cdn.jsdelivr.net/npm/firebase@*/**", lambda r: r.fulfill(
            path=ROOT / "node_modules" / "firebase" / r.request.url.split("/")[-1],
            content_type="text/javascript", headers={"Access-Control-Allow-Origin": "*"}))
        pg = ctx.new_page()
        pg.js_errors = []
        pg.on("pageerror", lambda e: pg.js_errors.append(str(e)))
        pg.goto(APP)
        ctxs.append((ctx, pg))
        return pg

    yield _ouvrir
    for ctx, pg in ctxs:
        erreurs = pg.js_errors
        ctx.close()
        assert erreurs == [], erreurs


@pytest.fixture
def page(ouvrir):
    return ouvrir()


def essai(pg, user, mdp=MDP):
    pg.fill("#lg-id", user)
    pg.fill("#lg-pw", mdp)
    pg.click("[data-act=login]")


def login(pg, user, mdp=MDP):
    essai(pg, user, mdp)
    pg.wait_for_selector("[data-act=logout]")
    pg.wait_for_function("S.reg === 'ok'")


CAMP = "77"


def campagne(*pages):
    """Ouvre une campagne dans la base et attend qu'elle arrive sur chaque page."""
    code, r = appel(f"{BASE}/campagnes/{CAMP}", champs({"name": "Inventaire test", "date": "2026-12-31", "status": "open", "openedBy": "Test"}), method="PATCH")
    assert code == 200, r
    for pg in pages:
        pg.wait_for_function(f"FB.campId === {CAMP} && S.cpt")


def attendre_envoi(pg):
    pg.wait_for_function("!FB.tSync && !FB.enCours")
