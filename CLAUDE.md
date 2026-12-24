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

- Application **un seul fichier** : `index.html` (HTML + CSS + JavaScript vanilla, sans build, sans framework).
- **Passage en vraie application, par étapes validées une à une par le porteur** : 1. connexion réelle (faite), 2. réglages (faite), 3. comptages (faite), 4. campagnes, 5. mise en ligne, 6. test pilote.
- **Firebase** : projet `inventaire-leg`, formule gratuite Spark, Firestore à Paris (`europe-west9`). Hébergement : GitHub Pages, branche `main`, dossier racine, https://fabianleg29.github.io/INVENTAIRE/ : **tout ce qui arrive dans `main` est en ligne** quelques minutes après. Pas de Firebase Storage : photos en petit format dans Firestore. Aucun lien avec le projet du plan de stockage.
- **Enregistré** : comptes, réglages, campagne ouverte, comptages, imports frigo. **Pas encore** : la clôture (`CLOTURE_ACTIVE = false`), dont l’archive figée doit être enregistrée à l’étape 4. `index.html` ne contient plus aucune donnée (ni prix, ni article, ni plan, ni archive du 30/09) : tout vient de Firebase.
- Demandes du porteur : **aucun inventaire d’essai ne doit rester** au vrai démarrage (campagnes, comptages, demandes d’articles et comptes d’essai) ; essai en ligne sur 2 zones d’abord.
- Dépendances chargées par CDN : `xlsx-js-style@1.2.0` (export Excel), `firebase@13.5.1` (fichiers `compat`, avec empreinte `integrity` à recalculer à chaque changement de version) et les polices Barlow (Google Fonts).

## Connexion et droits

- Administrateurs et responsables : adresse e-mail. Compteurs et producteurs : identifiant simple, transformé en `identifiant@inventaire-leg.firebaseapp.com` (`adresseDe()`), adresse qui ne reçoit aucun courrier.
- Profil : `users/{uid}` = `{ name, role, actif, email | login, zones, arts, societe? }`. Un compte sans profil, ou avec `actif` différent de `true`, n’ouvre rien.
- **La vraie sécurité est dans `firestore.rules`**, à recopier à la main dans la console Firebase à chaque modification (le dire au porteur). Tout nouveau type de donnée doit y être ajouté, avec un test dans `tests/test_regles.py`.
- Les prix vont dans une collection à part (`prix`), lisible par les administrateurs seulement. Penser aussi aux prix contenus dans `snap`.
- Le premier administrateur se crée à la main dans la console ; les suivants depuis Admin › Accès.
- Mot de passe oublié d’un compteur ou producteur : supprimer sa ligne dans Firebase › Authentication, puis « Recréer l’accès ».

## Réglages enregistrés

- Les écrans modifient `S` directement ; `planSync()` (appelé par `render()` et par chaque saisie) envoie ensuite **seulement les champs modifiés**. Les changements des autres appareils arrivent par `recevoir()`. Ne pas écrire dans Firestore ailleurs, sauf `saveUser()` et `setPhoto()`.
- Collections : `articles/{id}`, `conds/{id}`, `zones/{code}`, `plans/{id}`, `photos/{idArticle}` (`{ img }`, chargée à l’affichage par `photoDe()`), `prix/articles` (un seul document : `{ [idArticle]: { p: prix } }`), `reglages/etat` (témoin de la première mise en route).
- **Jamais de prix dans `articles`** : les règles le refusent. `status`, `who` et `uid` des zones n’y vont pas : ils sont avec les comptages.
- Firestore refuse les listes de listes : `zone.pts` est enregistré en texte JSON. Un document fait 1 Mo maximum (images de plan réduites à l’envoi).
- Nouveaux identifiants : `newId()` (uniques entre appareils). `o` = ordre d’affichage.
- Réaffichage venu d’un autre appareil : `renderDoux()`, qui attend la fin d’une saisie.
- Copie des réglages de départ : `tests/fixtures/reglages.json` (sert aux tests, et de secours si la base était perdue).

## Comptages enregistrés

- `campagnes/{id}` = `{ name, date, status, openedBy, openedAt }` ; `campagnes/{id}/zones/{code}` = `{ status, who, uid, counts: { idArticle: q }, lines: { idLigne: {…} }, extra }` ; `campagnes/{id}/imports/{id}` (`zones` en texte JSON).
- Une zone se réserve par `prendreZone()` (transaction, donc **réseau obligatoire**) ; ensuite `syncComptages()` envoie les différences. `isMine()` compare `uid`, pas le nom.
- Hors ligne : la saisie continue, une copie de secours est gardée dans le navigateur (`garderBrouillon()`) et reprise au rechargement (`reprendreBrouillon()`) si la zone est toujours réservée à la personne.
- Les règles vérifient que seul le compteur de la zone la modifie, et seulement si la campagne est ouverte. Administrateurs et responsables peuvent tout corriger.
- Une zone déjà utilisée dans la campagne en cours ne peut être ni renommée ni supprimée.
- **Producteurs** : on veut seulement savoir ce qu’ils ont chez eux appartenant à La Légumière. L’administrateur choisit les emballages dans Admin › Accès ou sur la fiche de l’article (même donnée : `users.arts`) ; la zone `PRn` est créée automatiquement (`completerProducteurs()`) et ne doit jamais être montrée à l’utilisateur.
- « Effacer cet inventaire d’essai » efface la campagne ouverte et tous ses comptages.

## Organisation du code (`index.html`)

Repères (commentaires `/* ---------- … ---------- */`) :

| Section | Contenu |
|---|---|
| Paramètres | Familles d’emballage (`FAMS`), catégories (`CATS`), étiquettes (`ETQ`), articles, conditionnements, zones, utilisateurs |
| `const S = {…}` | **État global unique** de l’application. Plans dans `S.plans`, campagnes dans `S.campaigns` |
| Outils | Helpers : `zoneById`, `artById`, rôles (`isAdmin`, `isResp`, `isCompteur`, `isProd`, `canPrice`), calculs |
| Rendu | Fonctions `view*()` qui renvoient du HTML (template strings). `render()` reconstruit `#app` en entier |
| Administration, Campagnes, Import CSV | Écrans Admin, `openCamp()`, `snapshot()`, import du plan de stockage frigo |
| Connexion et comptes (Firebase) | `startAuth()`, `onProfil()`, `creerCompte()`, `saveUser()`, écran de connexion |
| Reconnaissance par photo | Appel vision pour reconnaître un article |
| Actions | Objet `actions` indexé par `data-act` ; gestionnaires `input`/`change` indexés par attributs `data-*` |

Principes à respecter :

- Un clic sur un élément `data-act="xxx"` appelle `actions.xxx(el)` puis `render()`. Ajouter une action = ajouter une entrée dans `actions`.
- Toujours échapper le texte utilisateur avec `esc()` dans les templates.
- **Mise à jour des prix** : Admin › Prix (`viewPrix()`, `pxCompare()`), administrateur seulement. Tableau Excel ou CSV, rapproché par code, puis code inventaire, puis désignation ; aperçu obligatoire ; une case vide ou à zéro ne change rien ; un écart de 50 % ou plus n’est pas coché d’office.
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
- Statut de zone : `status`, `who` (nom affiché), `uid` (compte qui la réserve).
- Comptage emballage : `S.counts['ZONE|artId'] = quantité`
- Campagne : `{ id, name, date, status: 'open'|'closed', snap? }` ; `snap` = instantané compact figé à la clôture (prix compris).
- Import frigo : `{ id, campId, name, date, user, n, zones: [[zid, statutAvant, quiAvant]], skipped }`

## Zones et plans

- Plans issus de `docs/sources/MQ_D4.3_Plan_de_l_entreprise_V8.pdf` (2 pages).
- 33 zones selon `docs/sources/Liste_des_zones.docx`.
- Cellules frigo pour l’import CSV : Cellule 1, 2, 3 → `CE1`–`CE3` ; `C4` à `C7` ; Cellule 8 → `CE8`.
- Les zones restent modifiables dans **Admin › Zones** (renommer, redessiner, ajouter, supprimer).

## Points d’attention

- **Reconnaissance par photo** : masquée (`RECO_ACTIVE = false`). Elle utilise `fetch('https://api.anthropic.com/v1/messages')` **sans clé**. Cela ne fonctionne que dans l’aperçu Claude.
  En hébergement réel, passer par un petit serveur (proxy) qui détient la clé. **Ne jamais mettre de clé API dans `index.html` ni dans le dépôt.**
- **Le dépôt GitHub est public, c’est voulu** : le porteur du projet considère que les données déjà présentes (prix d’emballages, export du stock frigo…) ne sont pas sensibles. Ne jamais y mettre de mot de passe ni de clé secrète.

## Tester

```bash
pip install -r requirements-dev.txt
python -m playwright install chromium
npm install
pytest -q
```

Il faut aussi Java 21 ou plus. Si Chromium est déjà installé ailleurs, donner son chemin : `CHROMIUM=/chemin/chromium pytest -q`.
Les tests lancent un **faux Firebase local** (émulateur) avec des comptes de test : ils ne touchent jamais au vrai projet.
Ils couvrent les écrans (`test_app.py`), les comptes (`test_comptes.py`), les réglages (`test_reglages.py`), les comptages (`test_comptages.py`), les règles d’accès (`test_regles.py`) et **aucune erreur JavaScript**.
Après chaque modification, lancer les tests et ouvrir `index.html` dans un navigateur (ordinateur et largeur téléphone ~390 px).

## Documentation

- `docs/Inventaire_ecran_par_ecran.pdf` : récapitulatif des 25 écrans (base de la réorganisation des onglets).
- `docs/Inventaire_par_zones_presentation.pptx` : présentation du projet (but, fonctionnement, méthode).
- `docs/sources/` : fichiers d’origine fournis par La Légumière (plan, liste des zones, export articles, visuels étiquettes).

## Pistes ouvertes

- Réorganisation des fenêtres et onglets (voir le PDF écran par écran).
- Écarts entre campagnes (« on verra après »).
- 31 emballages sans prix, 5 articles au kilo, 4 doublons probables (fourreaux), emballages pas encore affectés à des zones.
- Le projet **Suivi des étiquettes** (QR sur les racks, lots) est volontairement **séparé** : ne pas le mélanger à ce dépôt.
