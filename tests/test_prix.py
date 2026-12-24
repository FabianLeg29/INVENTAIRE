"""Admin › Prix : mise à jour des prix à partir d'un tableau."""
from conftest import ROOT, attendre_envoi, login

TARIF = ROOT / "docs" / "sources" / "export_articles_emballages.xlsx"


def ouvrir_prix(page):
    login(page, "fab@exemple.fr")
    page.click("[data-act=nav][data-id=admin]")
    page.click("[data-act=adminTab][data-id=prix]")


def csv(page, texte, encodage="utf-8"):
    page.set_input_files("#prixInput", {"name": "tarif.csv", "mimeType": "text/csv", "buffer": texte.encode(encodage)})
    page.wait_for_function("S.px")


def prix(page, ref):
    return page.evaluate("(r) => S.articles.find(a => a.ref === r).prix", ref)


def test_tarif_excel_actuel(page):
    """Le vrai fichier est reconnu tout seul, et ne change rien puisque les prix sont les mêmes."""
    ouvrir_prix(page)
    page.set_input_files("#prixInput", str(TARIF))
    page.wait_for_function("S.px")
    r = page.evaluate("(() => { const r = pxCompare(); return [S.px.rows.length, r.change.length, r.pareil, r.vide, r.souci.length]; })()")
    assert r == [137, 0, 101, 36, 0]
    assert "déjà à jour" in page.inner_text("main")


def test_apercu_puis_validation(page):
    ouvrir_prix(page)
    avant = {k: prix(page, k) for k in ("EMB-001", "IFCO 4314", "IFCO 6410", "123757")}
    csv(page, "Tarif 2027;;\nCode;Désignation;Prix d'achat\n"
              "EMB-001;Palette;9,50 €\nifco 4314;;635\nIFCO 6410;;\n123757;;abc\nINCONNU;Truc;2\n", "windows-1252")
    txt = page.inner_text("main")
    assert "2 prix à changer" in txt and "1 sans prix" in txt and "2 à vérifier" in txt
    assert "article introuvable" in txt and "prix illisible" in txt
    # Rien n'a encore changé ; l'écart énorme (prix au mille ?) n'est pas coché.
    assert {k: prix(page, k) for k in avant} == avant
    assert page.locator("[data-act=pxChoix][aria-pressed=false]").count() == 1
    page.click("text=Mettre à jour 1 prix")
    attendre_envoi(page)
    page.reload()
    page.wait_for_function("S.reg === 'ok'")
    assert prix(page, "EMB-001") == 9.5
    assert {k: prix(page, k) for k in avant if k != "EMB-001"} == {k: v for k, v in avant.items() if k != "EMB-001"}


def test_prix_contradictoires_et_annulation(page):
    ouvrir_prix(page)
    avant = prix(page, "EMB-001")
    csv(page, "Code;Prix\nEMB-001;9,10\nEMB-001;9,20\n")
    assert "plusieurs prix différents" in page.inner_text("main")
    assert page.locator("[data-act=pxApply]").count() == 0
    page.click("[data-act=pxCancel]")
    assert prix(page, "EMB-001") == avant


def test_colonne_a_indiquer(page):
    ouvrir_prix(page)
    csv(page, "Code;Montant HT\nEMB-001;9,10\n")
    assert "Indiquez la colonne" in page.inner_text("main")
    page.select_option("[data-pxmap=prix]", "1")
    page.wait_for_selector("text=1 prix à changer")


def test_reserve_aux_administrateurs(page):
    login(page, "fab@exemple.fr")
    assert page.evaluate("(() => { S.me.role = 'responsable'; S.view = 'admin'; S.adminTab = 'prix'; render(); return document.querySelector('main').innerText; })()").count("Mise à jour des prix") == 0
    assert page.locator("[data-act=adminTab][data-id=prix]").count() == 0
