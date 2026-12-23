"""Règles d'accès : on interroge la base directement, comme le ferait quelqu'un qui contourne l'application."""
from conftest import BASE, appel, campagne, champs

COMPTEUR = {"name": "X", "role": "compteur", "actif": True}


def lire(chemin, jeton):
    return appel(f"{BASE}/{chemin}", jeton=jeton)[0]


def ecrire(chemin, d, jeton):
    return appel(f"{BASE}/{chemin}", champs(d), jeton=jeton, method="PATCH")[0]


def changer(uid, champ, v, jeton):
    return appel(f"{BASE}/users/{uid}?updateMask.fieldPaths={champ}", champs({champ: v}), jeton=jeton, method="PATCH")[0]


def test_prix_reserves_aux_administrateurs(comptes):
    assert ecrire("prix/1", {"prix": 9}, "owner") == 200
    for ident, (_, jeton) in comptes.items():
        attendu = 200 if ident == "fab@exemple.fr" else 403
        assert lire("prix/1", jeton) == attendu, ident
        assert ecrire("prix/1", {"prix": 9}, jeton) == attendu, ident
    assert lire("prix/1", None) == 403


def test_lecture_des_comptes(comptes):
    uid = {k: v[0] for k, v in comptes.items()}
    jeton = {k: v[1] for k, v in comptes.items()}
    assert lire("users", None) == 403
    assert lire("users", jeton["fab@exemple.fr"]) == 200
    assert lire("users", jeton["resp@exemple.fr"]) == 200
    for ident in ("marie", "earl.exemple", "parti"):
        assert lire("users", jeton[ident]) == 403, ident
        assert lire("users/" + uid[ident], jeton[ident]) == 200, ident
        assert lire("users/" + uid["fab@exemple.fr"], jeton[ident]) == 403, ident
    assert lire("users/" + uid["julien"], jeton["marie"]) == 200
    assert lire("users/" + uid["julien"], jeton["earl.exemple"]) == 403


def test_personne_ne_s_attribue_des_droits(comptes):
    for ident, (uid, jeton) in comptes.items():
        assert changer(uid, "role", "admin", jeton) == 403, ident
    parti, jeton = comptes["parti"]
    assert changer(parti, "actif", True, jeton) == 403
    marie = comptes["marie"][1]
    assert changer(comptes["julien"][0], "zones", ["CE1"], marie) == 403
    assert ecrire("users/nouveau", COMPTEUR, marie) == 403


def test_inscription_sauvage_sans_droit(comptes):
    from conftest import AUTH
    _, r = appel(f"{AUTH}/identitytoolkit.googleapis.com/v1/accounts:signUp?key=x",
                 {"email": "intrus@exemple.fr", "password": "intrus-123", "returnSecureToken": True}, jeton=None)
    uid, jeton = r["localId"], r["idToken"]
    assert ecrire("users/" + uid, {**COMPTEUR, "role": "admin"}, jeton) == 403
    assert lire("users", jeton) == 403
    assert lire("prix/1", jeton) == 403


def test_responsable_limite(comptes):
    jeton = comptes["resp@exemple.fr"][1]
    assert ecrire("users/n1", COMPTEUR, jeton) == 200
    assert ecrire("users/n2", {**COMPTEUR, "role": "admin"}, jeton) == 403
    assert changer("n1", "role", "admin", jeton) == 403
    assert changer(comptes["fab@exemple.fr"][0], "actif", False, jeton) == 403
    assert appel(f"{BASE}/users/{comptes['fab@exemple.fr'][0]}", jeton=jeton, method="DELETE")[0] == 403


def test_le_reste_est_ferme(comptes):
    jeton = comptes["fab@exemple.fr"][1]
    assert lire("autre/1", jeton) == 403
    assert ecrire("autre/1", {"a": 1}, jeton) == 403


def test_reglages_proteges(comptes):
    j = {k: v[1] for k, v in comptes.items()}
    art = {"name": "Carton", "cat": "emb", "zones": ["B1A"]}
    assert ecrire("articles/1", art, j["fab@exemple.fr"]) == 200
    # Jamais de prix dans un article, même par un administrateur : tout le monde lit les articles.
    assert ecrire("articles/2", {**art, "prix": 3}, j["fab@exemple.fr"]) == 403
    for ident in ("marie", "earl.exemple"):
        assert lire("articles/1", j[ident]) == 200
        for chemin in ("articles/1", "articles/3", "conds/1", "zones/B1A", "plans/1", "reglages/etat"):
            assert ecrire(chemin, art, j[ident]) == 403 or chemin == "articles/1", (ident, chemin)
        assert appel(f"{BASE}/articles/1?updateMask.fieldPaths=name", champs({"name": "Autre"}), jeton=j[ident], method="PATCH")[0] == 403
        assert appel(f"{BASE}/articles/1", jeton=j[ident], method="DELETE")[0] == 403
    assert lire("articles/1", j["parti"]) == 403
    assert lire("articles/1", None) == 403
    assert ecrire("articles/4", {**art, "pending": True}, j["marie"]) == 200
    assert ecrire("articles/5", {**art, "pending": True}, j["earl.exemple"]) == 403
    assert ecrire("photos/1", {"img": "data:image/png;base64,AAAA"}, j["marie"]) == 200
    assert ecrire("photos/1", {"img": "data:image/png;base64,AAAA"}, j["earl.exemple"]) == 403
    assert ecrire("photos/1", {"img": "A" * 400001}, j["marie"]) == 403


def test_producteur_ne_lit_que_ses_zones(comptes):
    jeton = comptes["earl.exemple"][1]
    for z in ("PR1", "PR9"):
        assert ecrire("zones/" + z, {"name": z, "page": 0}, comptes["fab@exemple.fr"][1]) == 200
    assert lire("zones/PR1", jeton) == 200
    assert lire("zones/PR9", jeton) == 403
    assert lire("zones", jeton) == 403
    assert lire("plans", jeton) == 403


def test_une_zone_prise_n_appartient_qu_a_son_compteur(comptes):
    u = {k: v[0] for k, v in comptes.items()}
    j = {k: v[1] for k, v in comptes.items()}
    z = "campagnes/77/zones/"
    prise = lambda ident, nom, statut="busy": {"status": statut, "who": nom, "uid": u[ident]}
    assert ecrire(z + "B1A", prise("marie", "Marie"), j["marie"]) == 403  # aucune campagne
    campagne()
    assert ecrire("campagnes/78", {"status": "open"}, j["marie"]) == 403
    assert ecrire(z + "B1A", prise("marie", "Marie", "done"), j["marie"]) == 403
    assert ecrire(z + "B1A", prise("marie", "Julien"), j["marie"]) == 403  # au nom d'un autre
    assert ecrire(z + "LP1", prise("marie", "Marie"), j["marie"]) == 403  # zone non attribuée
    assert ecrire(z + "B1A", prise("marie", "Marie"), j["marie"]) == 200
    assert ecrire(z + "B1A", prise("julien", "Julien"), j["julien"]) == 403
    assert ecrire(z + "B1A", prise("marie", "Marie", "free"), j["marie"]) == 403
    assert ecrire(z + "B1A", prise("marie", "Marie", "done"), j["marie"]) == 200
    assert ecrire(z + "B1A", prise("marie", "Marie"), j["marie"]) == 403  # terminée : plus de saisie
    assert ecrire(z + "B1A", prise("resp@exemple.fr", "Resp"), j["resp@exemple.fr"]) == 200
    assert ecrire(z + "PR1", prise("earl.exemple", "EARL Exemple"), j["earl.exemple"]) == 200
    assert ecrire(z + "PR9", prise("earl.exemple", "EARL Exemple"), j["earl.exemple"]) == 403
    assert lire(z + "PR1", j["earl.exemple"]) == 200
    assert lire(z + "B1A", j["earl.exemple"]) == 403
    assert lire(z + "B1A", j["parti"]) == 403
    assert lire("campagnes/77/imports", j["marie"]) == 403
    # Campagne clôturée : plus personne ne saisit.
    assert ecrire("campagnes/77", {"status": "closed"}, j["fab@exemple.fr"]) == 200
    assert ecrire(z + "PR1", prise("earl.exemple", "EARL Exemple", "done"), j["earl.exemple"]) == 403
    assert ecrire(z + "B1K", prise("resp@exemple.fr", "Resp"), j["resp@exemple.fr"]) == 403
