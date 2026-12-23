"""Règles d'accès : on interroge la base directement, comme le ferait quelqu'un qui contourne l'application."""
from conftest import BASE, appel, champs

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
