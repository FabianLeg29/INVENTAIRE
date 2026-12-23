# Inventaire par zones — La Légumière

Contexte pour Claude Code. À lire avant toute modification.

## Le projet

Application web d’inventaire trimestriel de La Légumière (Service Qualité, Fabian Le Gall).
On compte le stock **par zone** de l’entreprise, à partir d’un plan cliquable :

- **Emballages** : cartons, caisses, barquettes, filets, étiquettes… comptés en unité de comptage (paquet, unité…), convertis en pièces, valorisés au prix par pièce.
- **Matières premières** (légumes conditionnés ou en vrac) : produit → conditionnement → PCB → colis, puis n° de lot, nombre de colis et poids.
  Le nombre de colis inventorie l’emballage, le poids inventorie la matière première.
  Le chiffrage des emballages porte sur le total : stock vide + emballages contenus dans le stock conditionné.

Le porteur du projet se dit **novice en informatique** : expliquer simplement, en français, et éviter le jargon dans les messages et dans l’interface.

## État actuel

- Prototype **un seul fichier** : `index.html` (HTML + CSS + JavaScript vanilla, sans build, sans framework).
- **Aucune persistance** : les données sont en mémoire et repartent des données de démonstration à chaque rechargement.
  Cible prévue : Firebase (Firestore + Storage, rester sous **1 Go**) ou un hébergement local sur les PC de l’entreprise.
- Dépendances chargées par CDN : `xlsx-js-style@1.2.0` (export Excel) et les polices Barlow (Google Fonts).
- Comptes de démonstration (mot de passe `demo`) : `compta`, `fab` (admin), `marie`, `julien` (compteurs), `earl.exemple`, `gaec.test` (producteurs).
  **Ce n’est pas une vraie sécurité** : tout est côté navigateur. La vraie sécurité viendra avec l’hébergement serveur.

## Organisation du code (`index.html`)

Repères (commentaires `/* ---------- … ---------- */`) :

| Section | Contenu |
|---|---|
| Paramètres | Familles d’emballage (`FAMS`), catégories (`CATS`), étiquettes (`ETQ`), articles, conditionnements, zones, utilisateurs |
| `const S = {…}` | **État global unique** de l’application. Plans dans `S.plans`, campagnes dans `S.campaigns` |
| Outils | Helpers : `zoneById`, `artById`, rôles (`isAdmin`, `isResp`, `isCompteur`, `isProd`, `canPrice`), calculs |
| Rendu | Fonctions `view*()` qui renvoient du HTML (template strings). `render()` reconstruit `#app` en entier |
| Administration, Campagnes, Import CSV | Écrans Admin, `openCamp()`, `snapshot()`, import du plan de stockage frigo |
| Reconnaissance par photo | Appel vision pour reconnaître un article |
| Actions | Objet `actions` indexé par `data-act` ; gestionnaires `input`/`change` indexés par attributs `data-*` |

Principes à respecter :

- Un clic sur un élément `data-act="xxx"` appelle `actions.xxx(el)` puis `render()`. Ajouter une action = ajouter une entrée dans `actions`.
- Toujours échapper le texte utilisateur avec `esc()` dans les templates.
- Les prix ne s’affichent que si `canPrice()` (= administrateur / comptabilité).
- Seul l’administrateur crée des articles ; compteurs et responsables envoient une **demande** (`pending`) validée ensuite.
- Pas d’étape de validation du conditionné (décision du porteur). `viewValidation()` est un reste inutilisé, supprimable.
- Une zone ne peut pas être comptée deux fois : statut `free` → `busy` (verrouillée au nom du compteur) → `done`.
- Les lignes `isSorti()` (poids sortis) sont exclues du stock et listées à part.

## Modèle de données (résumé)

- Zone : `{ id, page, name, x, y, w, h, pts?, status, who, owner? }`
  `page` = id du plan. `x,y,w,h` = rectangle englobant. `pts` (optionnel) = liste de polygones `[[x,y],…]` quand la zone est tracée par points ou en plusieurs rectangles.
  Coordonnées dans le repère du plan (`plan.box`, en points du PDF).
- Plan : `{ id, name, img (data URL), box: [x,y,w,h], fit }`
- Ligne matière première : `{ zoneId, artId, condId, pcb, colisEmbId, colis, kg, lot, user, ligne, calibre, trait, sorti, imp }`
- Comptage emballage : `S.counts['ZONE|artId'] = quantité`
- Campagne : `{ id, name, date, status: 'open'|'closed', snap? }` ; `snap` = instantané compact figé à la clôture (prix compris).
- Import frigo : `{ id, campId, name, date, user, n, zones: [[zid, statutAvant, quiAvant]], skipped }`

## Zones et plans

- Plans issus de `docs/sources/MQ_D4.3_Plan_de_l_entreprise_V8.pdf` (2 pages).
- 33 zones selon `docs/sources/Liste_des_zones.docx`.
- Cellules frigo pour l’import CSV : Cellule 1, 2, 3 → `CE1`–`CE3` ; `C4` à `C7` ; Cellule 8 → `CE8`.
- Les zones restent modifiables dans **Admin › Zones** (renommer, redessiner, ajouter, supprimer).

## Points d’attention

- **Reconnaissance par photo** : `fetch('https://api.anthropic.com/v1/messages')` **sans clé**. Cela ne fonctionne que dans l’aperçu Claude.
  En hébergement réel, passer par un petit serveur (proxy) qui détient la clé. **Ne jamais mettre de clé API dans `index.html` ni dans le dépôt.**
- Le fichier contient les images des plans en base64 (~0,5 Mo) : éviter de réécrire le fichier entier, préférer des modifications ciblées.
- **Le dépôt GitHub est public, c’est voulu** : le porteur du projet considère que les données déjà présentes (prix d’emballages, export du stock frigo…) ne sont pas sensibles. Ne jamais y mettre de mot de passe ni de clé secrète.

## Tester

```bash
pip install -r requirements-dev.txt
python -m playwright install chromium
pytest -q
```

Les tests (`tests/test_app.py`) ouvrent `index.html` dans Chromium, se connectent avec les comptes de démo
et vérifient : plan, verrouillage de zone, comptage, import frigo (`tests/fixtures/stock-2026-11-20.csv`),
dessin de zone par points, vue producteur, et **aucune erreur JavaScript**.
Après chaque modification, lancer les tests et ouvrir `index.html` dans un navigateur (ordinateur et largeur téléphone ~390 px).

## Documentation

- `docs/Inventaire_ecran_par_ecran.pdf` : récapitulatif des 25 écrans (base de la réorganisation des onglets).
- `docs/Inventaire_par_zones_presentation.pptx` : présentation du projet (but, fonctionnement, méthode).
- `docs/sources/` : fichiers d’origine fournis par La Légumière (plan, liste des zones, export articles, visuels étiquettes).

## Pistes ouvertes

- Réorganisation des fenêtres et onglets (voir le PDF écran par écran).
- Persistance (Firebase ou local) et vraie authentification.
- Écarts entre campagnes (« on verra après »).
- 31 emballages sans prix, 5 articles au kilo, 4 doublons probables (fourreaux), emballages pas encore affectés à des zones.
- Le projet **Suivi des étiquettes** (QR sur les racks, lots) est volontairement **séparé** : ne pas le mélanger à ce dépôt.
