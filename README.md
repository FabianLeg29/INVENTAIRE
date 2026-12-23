# Inventaire par zones — La Légumière

Application web pour réaliser l’inventaire trimestriel de La Légumière, zone par zone, à partir du plan de l’entreprise :
emballages, matières premières (légumes conditionnés ou en vrac), stock des producteurs, campagnes d’inventaire et export Excel.

> En construction : les comptes, les réglages et les comptages sont enregistrés (Firebase). La clôture des campagnes n’est pas encore disponible.

## Ouvrir l’application

Double-cliquer sur `index.html` : elle s’ouvre dans le navigateur (Chrome ou Edge conseillés). Une connexion internet est nécessaire.

| Rôle | Connexion |
|---|---|
| Administrateur, responsable | adresse e-mail et mot de passe |
| Compteur, producteur | identifiant simple et mot de passe |

Les comptes se créent dans **Admin › Accès**.

## Contenu du dossier

```
index.html                 l’application (un seul fichier)
firestore.rules            règles d’accès à recopier dans la console Firebase
CLAUDE.md                  contexte du projet pour Claude Code
docs/                      présentation PowerPoint et récapitulatif écran par écran (PDF)
docs/sources/              fichiers d’origine : plan V8, liste des zones, export articles, visuels étiquettes
tests/                     tests automatiques (Playwright)
```

## Tests automatiques

```bash
pip install -r requirements-dev.txt
python -m playwright install chromium
npm install
pytest -q
```

Il faut aussi Java 21 ou plus. Les tests utilisent un faux Firebase local, jamais le vrai.

## Confidentialité

Le dépôt est **public**, c’est voulu : les données présentes (prix d’emballages, export du stock frigo) ne sont pas considérées comme sensibles. Ne jamais y mettre de mot de passe ni de clé secrète.
