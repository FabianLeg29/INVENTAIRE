"""Tests de fumée de l'application Inventaire (index.html), avec Playwright.

Lancer depuis la racine du dépôt :  pytest -q
"""
from pathlib import Path

import pytest
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
APP = (ROOT / "index.html").as_uri()
CSV = ROOT / "tests" / "fixtures" / "stock-2026-11-20.csv"


@pytest.fixture(scope="module")
def browser():
    with sync_playwright() as p:
        b = p.chromium.launch()
        yield b
        b.close()


@pytest.fixture
def page(browser):
    ctx = browser.new_context(viewport={"width": 1280, "height": 860})
    pg = ctx.new_page()
    pg.js_errors = []
    pg.on("pageerror", lambda e: pg.js_errors.append(str(e)))
    # Pas de réseau nécessaire pour ces tests : polices et service photo coupés.
    pg.route("https://fonts.*/**", lambda r: r.abort())
    pg.route("https://api.anthropic.com/**", lambda r: r.abort())
    pg.goto(APP)
    pg.wait_for_timeout(400)
    yield pg
    assert pg.js_errors == [], pg.js_errors
    ctx.close()


def login(pg, user):
    pg.fill("#lg-id", user)
    pg.fill("#lg-pw", "demo")
    pg.click("[data-act=login]")
    pg.wait_for_timeout(200)


def test_connexion_et_plans(page):
    login(page, "fab")
    assert page.evaluate("S.plans.length") == 2
    assert page.evaluate("S.zones.length") >= 33
    page.click('[data-act=planPage][data-id="2"]')
    page.wait_for_timeout(150)
    assert page.locator('g[data-id="CE8"]').count() == 1


def test_mauvais_mot_de_passe(page):
    page.fill("#lg-id", "fab")
    page.fill("#lg-pw", "faux")
    page.click("[data-act=login]")
    page.wait_for_timeout(150)
    assert page.evaluate("S.me") is None


def test_comptage_zone_verrouillee(page):
    login(page, "julien")
    page.evaluate("S.zoneId='LP1'; S.zoneTab='emb'; render()")
    page.click("[data-act=start]")
    page.wait_for_timeout(150)
    assert page.evaluate("zoneById('LP1').status") == "busy"
    assert page.evaluate("zoneById('LP1').who === S.user")
    page.click("[data-act=finish]")
    page.wait_for_timeout(150)
    assert page.evaluate("zoneById('LP1').status") == "done"


def test_prix_caches_aux_compteurs(page):
    login(page, "marie")
    assert page.evaluate("canPrice()") is False
    page.click("[data-act=nav][data-id=results]")
    page.wait_for_timeout(150)
    assert "€" not in page.inner_text("main")


def test_import_frigo_valide_les_cellules(page):
    login(page, "fab")
    page.click("[data-act=nav][data-id=admin]")
    page.click("[data-act=adminTab][data-id=import]")
    with page.expect_file_chooser() as fc:
        page.click("[data-act=impPick]")
    fc.value.set_files(str(CSV))
    page.wait_for_timeout(400)
    page.click("[data-act=impGo]")
    page.wait_for_timeout(300)
    done = page.evaluate("S.zones.filter(z => z.who === 'Import frigo').map(z => z.id).sort()")
    assert {"CE1", "CE2", "CE3", "C5", "C7", "CE8"} <= set(done)
    assert page.evaluate("S.lines.filter(l => l.imp).length") > 100
    # Suppression de l'import : les cellules reviennent à leur état précédent
    page.click("[data-act=impDel]")
    page.wait_for_timeout(200)
    assert page.evaluate("S.zones.filter(z => z.who === 'Import frigo').length") == 0


def test_dessin_zone_par_points(page):
    login(page, "fab")
    page.evaluate("S.view='admin'; S.adminTab='zones'; render()")
    page.click('[data-act=zPlace][data-id="COC"]')
    page.click("[data-act=placeClear]")
    page.click("[data-act=placeMode][data-m=pts]")
    page.wait_for_timeout(150)
    box = page.locator("#placeSvg").bounding_box()
    pts = [(.10, .75), (.25, .72), (.32, .85), (.20, .95)]
    for fx, fy in pts:
        page.mouse.click(box["x"] + box["width"] * fx, box["y"] + box["height"] * fy)
        page.wait_for_timeout(50)
    page.click("[data-act=placeClose]")
    page.click("[data-act=placeOk]")
    page.wait_for_timeout(150)
    z = page.evaluate("zoneById('COC')")
    assert len(z["pts"]) == 1 and len(z["pts"][0]) == 4


def test_vue_producteur(page):
    login(page, "earl.exemple")
    labels = page.locator("[data-act=nav]").all_inner_texts()
    assert len(labels) == 2


def test_affichage_telephone(browser):
    ctx = browser.new_context(viewport={"width": 390, "height": 844})
    pg = ctx.new_page()
    errs = []
    pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.route("https://fonts.*/**", lambda r: r.abort())
    pg.goto(APP)
    pg.wait_for_timeout(300)
    login(pg, "marie")
    width = pg.evaluate("document.documentElement.scrollWidth")
    assert width <= 390, f"la page déborde en largeur : {width}px"
    assert errs == []
    ctx.close()
