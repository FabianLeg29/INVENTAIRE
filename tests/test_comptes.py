"""Connexion et gestion des comptes, sur l'émulateur Firebase."""
from conftest import AUTH, PROJET, appel, attendre_envoi, essai, login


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


def test_zone_producteur_retrouvee_apres_rechargement(page):
    login(page, "fab@exemple.fr")
    comptes_admin(page)
    fiche(page, "EARL Exemple").locator("[data-act=uNewZone]").click()
    page.wait_for_function("!!zoneById('PR2')")
    attendre_envoi(page)
    page.reload()
    page.wait_for_function("S.reg === 'ok' && !!zoneById('PR2')")
    assert page.evaluate("zoneById('PR2').owner") == "EARL Exemple"


def test_mot_de_passe_oublie(page):
    page.fill("#lg-id", "marie")
    page.click("[data-act=forgot]")
    page.wait_for_selector("text=demandez un nouveau mot de passe")
    page.fill("#lg-id", "fab@exemple.fr")
    page.click("[data-act=forgot]")
    page.wait_for_selector("text=un e-mail vient d’être envoyé")
