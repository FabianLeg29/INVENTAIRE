# Inventaire par zones — La Légumière

Application web pour réaliser l’inventaire trimestriel de La Légumière, zone par zone, à partir du plan de l’entreprise :
emballages, matières premières (légumes conditionnés ou en vrac), stock des producteurs, campagnes d’inventaire et export Excel.

> Prototype : les données ne sont pas encore enregistrées. À chaque rechargement, l’application repart des données de démonstration.

## Ouvrir l’application

Double-cliquer sur `index.html` : elle s’ouvre dans le navigateur (Chrome ou Edge conseillés). Une connexion internet est nécessaire pour l’export Excel et les polices.

Comptes de démonstration (mot de passe `demo`) :

| Identifiant | Rôle |
|---|---|
| `compta`, `fab` | Administrateur (accès complet, voit les prix) |
| `marie`, `julien` | Compteurs |
| `earl.exemple`, `gaec.test` | Producteurs |

## Contenu du dossier

```
index.html                 l’application (un seul fichier)
CLAUDE.md                  contexte du projet pour Claude Code
docs/                      présentation PowerPoint et récapitulatif écran par écran (PDF)
docs/sources/              fichiers d’origine : plan V8, liste des zones, export articles, visuels étiquettes
tests/                     tests automatiques (Playwright)
```

## Tests automatiques

```bash
pip install -r requirements-dev.txt
python -m playwright install chromium
pytest -q
```

## Confidentialité

Le dépôt est **public**, c’est voulu : les données présentes (prix d’emballages, export du stock frigo) ne sont pas considérées comme sensibles. Ne jamais y mettre de mot de passe ni de clé secrète.
