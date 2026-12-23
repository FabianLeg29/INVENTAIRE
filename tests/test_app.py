"""Tests de fumée de l'application Inventaire (index.html), avec Playwright.

Lancer depuis la racine du dépôt :  pytest -q
"""
from conftest import ROOT, campagne, essai, login

CSV = ROOT / "tests" / "fixtures" / "stock-2026-11-20.csv"


def test_connexion_et_plans(page):
    login(page, "fab@exemple.fr")
    assert page.evaluate("S.plans.length") == 2
    assert page.evaluate("S.zones.length") >= 33
    page.click('[data-act=planPage][data-id="2"]')
    page.wait_for_timeout(150)
    assert page.locator('g[data-id="CE8"]').count() == 1


def test_mauvais_mot_de_passe(page):
    essai(page, "fab@exemple.fr", "mauvais-mdp")
    page.wait_for_selector("text=Identifiant ou mot de passe incorrect")
    assert page.evaluate("S.me") is None


def test_comptage_zone_verrouillee(page):
    login(page, "julien")
    campagne(page)
    page.evaluate("S.zoneId='LP1'; S.zoneTab='emb'; render()")
    page.click("[data-act=start]")
    page.wait_for_selector("[data-act=finish]")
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
    login(page, "fab@exemple.fr")
    campagne(page)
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
    login(page, "fab@exemple.fr")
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
    campagne(page)
    page.wait_for_selector("text=Stock EARL Exemple")
    assert page.evaluate("S.zones.map(z => z.id)") == ["PR1"]


def test_affichage_telephone(ouvrir):
    pg = ouvrir(390, 844)
    login(pg, "marie")
    assert pg.evaluate("document.documentElement.scrollWidth") <= 390
    pg.click("[data-act=logout]")
    login(pg, "fab@exemple.fr")
    pg.evaluate("S.view='admin'; S.adminTab='acces'; render()")
    pg.wait_for_selector("text=Marie")
    assert pg.evaluate("document.documentElement.scrollWidth") <= 390


def test_reconnaissance_photo_masquee(page):
    login(page, "julien")
    campagne(page)
    page.evaluate("S.zoneId='LP1'; render()")
    page.click("[data-act=start]")
    page.wait_for_selector("[data-act=finish]")
    assert page.locator("[data-act=recoStart]").count() == 0


def test_aucune_donnee_fictive(page):
    login(page, "marie")
    assert page.evaluate("S.zones.length") == 34
    assert page.evaluate("S.campaigns.filter(c => c.status === 'open').length") == 0
    assert page.evaluate("S.zones.every(z => z.status === 'free')")
    assert page.evaluate("Object.keys(S.counts).length + S.lines.length") == 0
