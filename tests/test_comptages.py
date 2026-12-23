"""Comptages enregistrés : verrou de zone, partage, coupures de réseau, import frigo, suppression d'une campagne d'essai."""
from conftest import CAMP, ROOT, attendre_envoi, campagne, documents, login

CSV = ROOT / "tests" / "fixtures" / "stock-2026-11-20.csv"
MP = 20  # Échalote traditionnelle


def ouvrir_zone(pg, zid):
    pg.evaluate(f"S.view='plan'; actions.openZone({{ dataset: {{ id: '{zid}' }} }})")


def prendre(pg, zid):
    ouvrir_zone(pg, zid)
    pg.click("[data-act=start]")
    pg.wait_for_selector("[data-act=finish]")


def recharger(pg):
    pg.reload()
    pg.wait_for_function("S.reg === 'ok' && S.cpt")


def test_comptage_garde_et_partage(page, ouvrir):
    login(page, "marie")
    admin = ouvrir()
    login(admin, "fab@exemple.fr")
    campagne(page, admin)
    prendre(page, "B1A")
    page.fill("input[data-key='B1A|1']", "34")
    page.click("[data-act=inc][data-key='B1A|1']")
    admin.wait_for_function("S.counts['B1A|1'] === 35 && zoneById('B1A').who === 'Marie' && zoneById('B1A').status === 'busy'")
    attendre_envoi(page)
    recharger(page)
    ouvrir_zone(page, "B1A")
    assert page.input_value("input[data-key='B1A|1']") == "35"
    page.click("[data-act=finish]")
    admin.wait_for_function("zoneById('B1A').status === 'done'")
    # Le responsable rouvre puis débloque.
    ouvrir_zone(admin, "B1A")
    admin.click("[data-act=reopen]")
    page.wait_for_function("zoneById('B1A').who === 'Fab'")
    admin.click("[data-act=unlock]") if admin.locator("[data-act=unlock]").count() else admin.evaluate("actions.unlock()")
    page.wait_for_function("zoneById('B1A').status === 'free'")
    assert page.evaluate("S.counts['B1A|1']") == 35


def test_deux_appareils_ne_prennent_pas_la_meme_zone(ouvrir):
    a, b = ouvrir(), ouvrir()
    login(a, "fab@exemple.fr")
    login(b, "marie")
    campagne(a, b)
    for pg in (a, b):
        ouvrir_zone(pg, "B1K")
        pg.wait_for_selector("[data-act=start]")
    a.evaluate("document.querySelector('[data-act=start]').click()")
    b.evaluate("document.querySelector('[data-act=start]') && document.querySelector('[data-act=start]').click()")
    for pg in (a, b):
        pg.wait_for_function("!S.prise && zoneById('B1K').status === 'busy'")
    assert sorted([a.locator("[data-act=finish]").count(), b.locator("[data-act=finish]").count()]) == [0, 1]
    assert a.evaluate("zoneById('B1K').who") == b.evaluate("zoneById('B1K').who")


def test_lignes_matieres_premieres(page, ouvrir):
    login(page, "julien")
    admin = ouvrir()
    login(admin, "fab@exemple.fr")
    campagne(page, admin)
    prendre(page, "LP1")
    page.click("[data-act=zoneTab][data-id=mp]")
    page.click(f"#art-{MP} [data-act=addLine]")
    page.click(f"#art-{MP} [data-act=addLine]")
    lignes = page.locator(f"#art-{MP} .line")
    lignes.nth(0).locator("[data-f=lot]").fill("L1")
    lignes.nth(0).locator("[data-f=kg]").fill("120.5")
    lignes.nth(1).locator("[data-f=lot]").fill("L2")
    admin.wait_for_function("S.lines.map(l => l.lot + '/' + l.kg).join() === 'L1/120.5,L2/'")
    lignes.nth(1).locator("[data-act=delLine]").click()
    admin.wait_for_function("S.lines.length === 1")
    attendre_envoi(page)
    recharger(page)
    assert page.evaluate("S.lines.map(l => [l.lot, l.kg, l.user])") == [["L1", "120.5", "Julien"]]


def test_coupure_reseau_puis_page_fermee(page):
    login(page, "marie")
    campagne(page)
    prendre(page, "B1A")
    attendre_envoi(page)
    # Réseau coupé : l'envoi reste bloqué, puis la page est fermée avant son retour.
    page.evaluate("FB.db.disableNetwork()")
    page.fill("input[data-key='B1A|1']", "12")
    page.wait_for_function("FB.enCours > 0")
    page.on("dialog", lambda d: d.accept())
    recharger(page)
    page.wait_for_selector("text=Saisies non envoyées retrouvées")
    attendre_envoi(page)
    z = {d["name"].split("/")[-1]: d["fields"] for d in documents(f"campagnes/{CAMP}/zones")}
    assert z["B1A"]["counts"]["mapValue"]["fields"]["1"]["integerValue"] == "12"
    assert page.evaluate(f"localStorage.getItem('inventaire-brouillon')") is None


def test_coupure_reseau_courte(page):
    login(page, "marie")
    campagne(page)
    prendre(page, "B1A")
    attendre_envoi(page)
    page.evaluate("FB.db.disableNetwork()")
    page.fill("input[data-key='B1A|1']", "9")
    page.wait_for_function("FB.enCours > 0")
    page.click("[data-act=finish]")
    page.wait_for_timeout(700)
    page.evaluate("FB.db.enableNetwork()")
    attendre_envoi(page)
    z = {d["name"].split("/")[-1]: d["fields"] for d in documents(f"campagnes/{CAMP}/zones")}
    assert z["B1A"]["status"]["stringValue"] == "done"


def test_producteur_ne_recoit_que_son_stock(page, ouvrir):
    login(page, "marie")
    earl = ouvrir()
    login(earl, "earl.exemple")
    campagne(page, earl)
    prendre(page, "B1A")
    page.click("[data-act=inc][data-key='B1A|1']")
    prendre(earl, "PR1")
    earl.click(f"#art-{MP} [data-act=addLine]")
    earl.locator(f"#art-{MP} [data-f=kg]").fill("50")
    page.wait_for_function("S.lines.some(l => l.zoneId === 'PR1' && l.kg === '50')")
    attendre_envoi(page)
    assert earl.evaluate("[Object.keys(S.counts).length, S.zones.length]") == [0, 1]


def test_import_frigo_partage_puis_retire(page, ouvrir):
    login(page, "fab@exemple.fr")
    marie = ouvrir()
    login(marie, "marie")
    campagne(page, marie)
    page.evaluate("S.view='admin'; S.adminTab='import'; render()")
    with page.expect_file_chooser() as fc:
        page.click("[data-act=impPick]")
    fc.value.set_files(str(CSV))
    page.click("[data-act=impGo]")
    n = page.evaluate("S.lines.length")
    assert n > 0
    marie.wait_for_function(f"S.lines.length === {n} && zoneById('CE1').who === 'Import frigo'")
    attendre_envoi(page)
    recharger(page)
    page.wait_for_function("S.imports.length === 1 && S.imports[0].zones.length > 0")
    page.evaluate("actions.impDel({ dataset: { id: S.imports[0].id } })")
    marie.wait_for_function("S.lines.length === 0 && zoneById('CE1').status === 'free'")


def test_refuser_une_demande_efface_son_comptage(page, ouvrir):
    login(page, "fab@exemple.fr")
    marie = ouvrir()
    login(marie, "marie")
    campagne(page, marie)
    prendre(marie, "B1A")
    marie.click("[data-act=openAdd]")
    marie.click("[data-act=addCat][data-id=emb]")
    marie.fill("#na-name", "Inconnu")
    marie.click("[data-act=createArt]")
    ident = marie.evaluate("S.articles.find(a => a.name === 'Inconnu').id")
    marie.click(f"[data-act=inc][data-key='B1A|{ident}']")
    page.wait_for_function(f"S.counts['B1A|{ident}'] === 1")
    page.evaluate(f"actions.rqRefuse({{ dataset: {{ id: '{ident}' }} }})")
    marie.wait_for_function(f"!artById({ident})")
    attendre_envoi(page)
    z = {d["name"].split("/")[-1]: d["fields"] for d in documents(f"campagnes/{CAMP}/zones")}
    assert str(ident) not in z["B1A"].get("counts", {}).get("mapValue", {}).get("fields", {})


def test_ouvrir_puis_supprimer_une_campagne_d_essai(page, ouvrir):
    login(page, "fab@exemple.fr")
    marie = ouvrir()
    login(marie, "marie")
    page.evaluate("S.view='admin'; S.adminTab='camp'; render()")
    page.click("[data-act=campOpen]")
    marie.wait_for_function("!!openCamp() && S.cpt")
    prendre(marie, "B1A")
    marie.click("[data-act=inc][data-key='B1A|1']")
    page.wait_for_function("S.counts['B1A|1'] === 1")
    camp = page.evaluate("FB.campId")
    page.click("[data-act=campDel]")
    page.click("[data-act=campDelYes]")
    marie.wait_for_function("!openCamp() && zoneById('B1A').status === 'free' && !Object.keys(S.counts).length")
    page.wait_for_selector("text=Campagne supprimée")
    assert documents("campagnes") == [] and documents(f"campagnes/{camp}/zones") == []
    assert page.evaluate("S.campaigns.length") == 1  # l'archive du 30/09 reste


def test_zone_deja_comptee_non_renommable(page):
    login(page, "fab@exemple.fr")
    campagne(page)
    prendre(page, "B1A")
    assert page.evaluate("renameZone('B1A', 'B1Z')") is False
