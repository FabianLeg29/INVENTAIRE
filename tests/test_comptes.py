"""Connexion et gestion des comptes, sur l'émulateur Firebase."""
from conftest import AUTH, PROJET, appel, campagne, essai, login


def comptes_admin(pg):
    pg.click("[data-act=nav][data-id=admin]")
    pg.click("[data-act=adminTab][data-id=acces]")
    pg.wait_for_selector("text=Julien")


def fiche(pg, nom):
    return pg.locator(".cards > .line").filter(has=pg.locator(".item-name", has_text=nom))


def test_compte_desactive_ou_sans_profil(page):
    essai(page, "parti")
    page.wait_for_selector("text=Ce compte est désactivé")
    appel(f"{AUTH}/identitytoolkit.googleapis.com/v1/accounts:signUp?key=x",
          {"email": "intrus@exemple.fr", "password": "intrus-123"}, jeton=None)
    essai(page, "intrus@exemple.fr", "intrus-123")
    page.wait_for_selector("text=pas encore d’accès")
    assert page.evaluate("S.me") is None


def test_session_gardee_apres_rechargement(page):
    login(page, "marie")
    page.reload()
    page.wait_for_selector("[data-act=logout]")
    assert page.evaluate("S.me.name") == "Marie"
    page.click("[data-act=logout]")
    page.wait_for_selector("#lg-id")
    page.reload()
    page.wait_for_selector("#lg-id")


def test_creer_un_compteur_qui_se_connecte(page, ouvrir):
    login(page, "fab@exemple.fr")
    comptes_admin(page)
    page.click("[data-act=uNew]")
    page.fill("#nu-name", "Paul")
    page.fill("#nu-login", "paul martin")
    page.fill("#nu-pw", "abc123")
    page.click("[data-act=uCreate]")
    page.wait_for_selector("text=sans espace")
    page.fill("#nu-login", "marie")
    page.click("[data-act=uCreate]")
    page.wait_for_selector("text=déjà pris")
    page.fill("#nu-login", "paul")
    page.click("[data-act=uCreate]")
    page.wait_for_selector("text=Compte créé pour Paul")
    assert page.evaluate("S.me.name") == "Fab"  # l'administrateur reste connecté
    fiche(page, "Paul").locator("[data-act=uZone][data-id=CE2]").click()
    page.wait_for_function("S.users.find(u => u.login === 'paul').zones.includes('CE2')")
    autre = ouvrir()
    login(autre, "paul", "abc123")
    autre.wait_for_function("S.me.zones.includes('CE2')")
    # Désactivé par l'administrateur : il est déconnecté tout de suite.
    fiche(page, "Paul").locator("[data-act=uActif]").click()
    autre.wait_for_selector("text=Ce compte est désactivé")


def test_creer_un_responsable_envoie_un_email(page):
    login(page, "fab@exemple.fr")
    comptes_admin(page)
    page.click("[data-act=uNew]")
    page.select_option("#nu-role", "responsable")
    page.fill("#nu-name", "Alice")
    page.fill("#nu-email", "alice@exemple.fr")
    page.click("[data-act=uCreate]")
    page.wait_for_selector("text=Un e-mail lui permet")
    _, r = appel(f"{AUTH}/emulator/v1/projects/{PROJET}/oobCodes")
    assert [c["email"] for c in r["oobCodes"]][-1] == "alice@exemple.fr"


def test_recreer_un_acces_garde_les_zones(page, ouvrir, comptes):
    login(page, "fab@exemple.fr")
    comptes_admin(page)
    fiche(page, "Marie").locator("[data-act=uRedo]").click()
    page.fill("#nu-pw", "nouveau-mdp")
    page.click("[data-act=uCreate]")
    page.wait_for_selector("text=Un ancien accès existe encore")
    # Suppression faite à la main dans la console Firebase.
    appel(f"{AUTH}/identitytoolkit.googleapis.com/v1/projects/{PROJET}/accounts:delete", {"localId": comptes["marie"][0]})
    page.click("[data-act=uCreate]")
    page.wait_for_selector("text=Accès recréé pour Marie")
    assert page.evaluate("S.users.filter(u => u.login === 'marie').length") == 1
    autre = ouvrir()
    login(autre, "marie", "nouveau-mdp")
    assert autre.evaluate("S.me.zones") == ["B1A", "B1K"]


def test_producteur_compte_les_emballages_choisis(page, ouvrir):
    """Aucune zone à créer : l'administrateur choisit les emballages, le producteur les compte."""
    login(page, "fab@exemple.fr")
    comptes_admin(page)
    page.click("[data-act=uNew]")
    page.select_option("#nu-role", "producteur")
    page.fill("#nu-name", "GAEC Neuf")
    page.fill("#nu-login", "gaec")
    page.fill("#nu-pw", "abc123")
    page.click("[data-act=uCreate]")
    page.wait_for_function("S.users.some(u => u.login === 'gaec' && u.zones.length === 1)")
    fiche(page, "GAEC Neuf").locator("[data-act=uEmb]").click()
    page.locator(".sheet [data-act=uArt]").nth(60).click()  # la liste ne remonte pas en haut
    page.wait_for_selector(".sheet [data-act=uArt][aria-pressed=true]")
    assert page.evaluate("$('.sheet').scrollTop + $('.sheet-body').scrollTop") > 500
    page.locator(".sheet [data-act=uArt][aria-pressed=true]").click()
    page.fill("#pesrch", "palette europe")
    page.click(".sheet [data-act=uArt][data-id='1']")
    page.wait_for_selector(".sheet [data-act=uArt][data-id='1'][aria-pressed=true]")
    page.click(".sheet .btn[data-act=closeSheet]")
    campagne(page)
    gaec = ouvrir(390, 844)
    login(gaec, "gaec", "abc123")
    gaec.wait_for_function("S.cpt")
    assert "zone" not in gaec.inner_text("main").lower().replace("période", "")
    gaec.click("text=Compter mon stock")
    gaec.click("[data-act=start]")
    gaec.wait_for_selector("[data-act=finish]")
    assert gaec.locator(".panel .item").count() == 1
    gaec.fill(".panel input.qty", "18")
    assert "zone" not in gaec.inner_text(".panel").lower()
    gaec.click("[data-act=finish]")
    page.wait_for_function("Object.values(S.counts).includes(18)")
    gaec.click("[data-act=nav][data-id=results]")
    assert "18" in gaec.inner_text("main") and "€" not in gaec.inner_text("main")
    page.click("[data-act=nav][data-id=results]")
    assert "chez GAEC Neuf : 18" in page.inner_text("main")
    # La ligne est bien dans l'export.
    with page.expect_download() as d:
        page.click("[data-act=csvOnly]")
    assert "Emballage vide chez GAEC Neuf" in open(d.value.path(), encoding="utf-8").read()


def test_producteurs_sur_la_fiche_article(page):
    """La fiche d'un emballage montre les producteurs par leur nom ; même réglage que dans Accès."""
    login(page, "fab@exemple.fr")
    page.click("[data-act=nav][data-id=articles]")
    puce = page.locator("main [data-act=uArt][data-id='1']")
    puce.wait_for()
    assert puce.inner_text() == "EARL Exemple"
    assert page.locator("main [data-act=toggleZone][data-id=PR1]").count() == 0
    avant = puce.get_attribute("aria-pressed")
    apres = "false" if avant == "true" else "true"
    puce.click()
    page.wait_for_selector(f"main [data-act=uArt][data-id='1'][aria-pressed={apres}]")
    page.reload()
    page.wait_for_function("S.reg === 'ok' && S.users.length > 1")
    choisi = page.evaluate("S.users.find(u => u.login === 'earl.exemple').arts.includes(1)")
    assert choisi == (apres == "true")


def test_mot_de_passe_oublie(page):
    page.fill("#lg-id", "marie")
    page.click("[data-act=forgot]")
    page.wait_for_selector("text=demandez un nouveau mot de passe")
    page.fill("#lg-id", "fab@exemple.fr")
    page.click("[data-act=forgot]")
    page.wait_for_selector("text=un e-mail vient d’être envoyé")
