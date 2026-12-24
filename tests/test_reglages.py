"""Réglages enregistrés : ils survivent au rechargement et arrivent sur les autres appareils."""
from conftest import BASE, DEPART, ROOT, appel, attendre_envoi, campagne, documents, essai, login

PIXEL = ("data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg==")


def recharger(pg):
    attendre_envoi(pg)
    pg.reload()
    pg.wait_for_function("S.reg === 'ok'")


def champ_prix(pg, ident):
    pg.evaluate("S.view='articles'; S.artTab='emb'; S.artSearch='Carton 30'; render()")
    return pg.locator(f"[data-eprix='{ident}']")


def test_base_vide(ouvrir_vide):
    pg = ouvrir_vide()
    essai(pg, "marie")
    pg.wait_for_selector("text=Aucun réglage n’est enregistré")


def test_chargement_et_menage_des_anciennes_quantites(ouvrir):
    marie = ouvrir()
    login(marie, "marie")
    marie.wait_for_timeout(900)
    assert marie.evaluate("FB.enCours") == 0  # un compteur n'efface rien
    assert any("prev" in d["fields"] for d in documents("articles"))
    pg = ouvrir()
    login(pg, "fab@exemple.fr")
    assert pg.evaluate("[S.articles.length, S.conds.length, S.zones.length, S.plans.length]") == [222, 3, 34, 2]
    assert pg.evaluate("S.articles.filter(a => a.prix > 0).length") > 150
    pg.wait_for_timeout(900)
    attendre_envoi(pg)
    arts, prix = documents("articles"), documents("prix")[0]["fields"]
    assert len(arts) == 222 and len(documents("photos")) == 64
    assert not any(k in d["fields"] for d in arts for k in ("prev", "prix", "photo"))
    assert not any("v" in v["mapValue"]["fields"] for v in prix.values())
    # Tous les prix sont restés identiques.
    avant = next(d for d in DEPART if d["name"].endswith("/prix/articles"))["fields"]
    p = lambda f: {k: v["mapValue"]["fields"]["p"] for k, v in f.items() if "p" in v["mapValue"]["fields"]}
    assert p(prix) == p(avant)
    # Rien n'est renvoyé ensuite.
    pg.reload()
    pg.wait_for_function("S.reg === 'ok'")
    pg.wait_for_timeout(900)
    assert pg.evaluate("[FB.enCours, !!FB.tSync]") == [0, False]


def test_aucun_prix_ni_inventaire_dans_la_page():
    page = (ROOT / "index.html").read_text(encoding="utf-8")
    assert len(page) < 250_000
    for trace in ("IFCO 4314", "WG PAPIER NEUTRE", "30/09/2026", "data:image/jpeg;base64,/9j"):
        assert trace not in page


def test_modifications_gardees(page):
    login(page, "fab@exemple.fr")
    champ_prix(page, 2).fill("0.55")
    page.evaluate("S.artTab='cond'; render()")
    page.fill("[data-cname='101']", "Filet 500 g test")
    page.evaluate("S.view='admin'; S.adminTab='zones'; render()")
    page.fill("[data-zname='COC']", "Cocaign bis")
    recharger(page)
    assert page.evaluate("[artById(2).prix, condById(101).name, zoneById('COC').name]") == [0.55, "Filet 500 g test", "Cocaign bis"]


def test_zone_dessinee_renommee_supprimee(page):
    login(page, "fab@exemple.fr")
    page.evaluate("zoneById('COC').pts = [[[1,2],[30,4],[5,60]],[[9,9],[8,8],[7,1]]]; renameZone('B1A', 'B1Z'); actions.zDel({ dataset: { id: 'EX4' } })")
    page.wait_for_function("S.users.find(u => u.login === 'marie').zones.includes('B1Z')")
    recharger(page)
    assert page.evaluate("zoneById('COC').pts") == [[[1, 2], [30, 4], [5, 60]], [[9, 9], [8, 8], [7, 1]]]
    assert page.evaluate("[!!zoneById('B1A'), !!zoneById('B1Z'), !!zoneById('EX4')]") == [False, True, False]
    assert "B1Z" in page.evaluate("artById(1).zones")


def test_visible_sur_un_autre_appareil_sans_les_prix(page, ouvrir):
    login(page, "fab@exemple.fr")
    marie = ouvrir()
    login(marie, "marie")
    page.evaluate("const a = artById(2); a.name = 'Carton neuf'; a.prix = 1.23; render()")
    marie.wait_for_function("artById(2).name === 'Carton neuf'")
    assert marie.evaluate("S.articles.every(a => !a.prix)")
    page.evaluate("S.articles = S.articles.filter(a => a.id !== 1); render()")
    marie.wait_for_function("!artById(1)")
    attendre_envoi(page)
    assert "1" not in documents("prix")[0]["fields"]


def test_deux_administrateurs_en_meme_temps(page, ouvrir):
    login(page, "fab@exemple.fr")
    autre = ouvrir()
    login(autre, "fab@exemple.fr")
    champ = champ_prix(page, 2)
    champ.fill("7")
    autre.evaluate("artById(2).name = 'Carton 30 bis'; artById(3).prix = 8; render()")
    page.wait_for_function("artById(2).name === 'Carton 30 bis' && artById(3).prix === 8")
    # La saisie en cours n'est ni effacée ni interrompue.
    assert champ.input_value() == "7"
    assert page.evaluate("document.activeElement.dataset.eprix") == "2"
    autre.wait_for_function("artById(2).prix === 7 && artById(2).name === 'Carton 30 bis'")


def test_photo_enregistree_et_chargee_ailleurs(page, ouvrir):
    login(page, "fab@exemple.fr")
    page.evaluate(f"setPhoto(artById(2), '{PIXEL}'); render()")
    attendre_envoi(page)
    marie = ouvrir()
    login(marie, "marie")
    marie.evaluate("S.view='articles'; S.artTab='emb'; S.artSearch='Carton 30'; render()")
    marie.wait_for_selector("[data-act=photo][data-id='2'] img")


def test_demande_article_par_un_compteur(page, ouvrir):
    login(page, "fab@exemple.fr")
    marie = ouvrir()
    login(marie, "marie")
    campagne(marie)
    marie.evaluate("S.zoneId='B1A'; render()")
    marie.click("[data-act=start]")
    marie.click("[data-act=openAdd]")
    marie.click("[data-act=addCat][data-id=emb]")
    marie.fill("#na-name", "Carton mystère")
    marie.click("[data-act=createArt]")
    page.wait_for_function("S.articles.some(a => a.pending && a.name === 'Carton mystère')")
    page.evaluate("S.view='articles'; render()")
    page.locator(".item", has_text="Marie").filter(has=page.locator("[data-act=rqOk]")).locator("[data-act=rqOk]").click()
    marie.wait_for_function("S.articles.some(a => !a.pending && a.name === 'Carton mystère')")


def test_refus_de_la_base_annule_la_modification(page):
    login(page, "marie")
    page.evaluate("artById(2).name = 'Pirate'; render()")
    page.wait_for_selector("text=Non enregistré")
    page.wait_for_function("artById(2).name === 'Carton 30 × 40'")


def test_deconnexion_enregistre_et_efface_l_ecran(page):
    login(page, "fab@exemple.fr")
    page.evaluate("artById(2).name = 'Dernière minute'; render()")
    page.click("[data-act=logout]")
    page.wait_for_selector("#lg-id")
    assert page.evaluate("S.articles.length + Object.keys(FB.prixVu).length") == 0
    code, d = appel(f"{BASE}/articles/2")
    assert d["fields"]["name"]["stringValue"] == "Dernière minute"
