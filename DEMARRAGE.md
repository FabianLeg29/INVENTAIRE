# Mettre le projet sur GitHub et dans Claude Code

## 1. Décompresser

Décompresser `inventaire-legumiere.zip` dans un dossier de travail, par exemple `Documents\Projets\inventaire-legumiere`.

## 2. Créer le dépôt GitHub (privé)

1. Sur github.com, bouton **New repository**.
2. Nom : `inventaire-legumiere`. Cocher **Private**. Ne rien ajouter d’autre (pas de README, pas de .gitignore : ils sont déjà dans le dossier).
3. Cliquer **Create repository**.

### Option A : sans ligne de commande

Sur la page du dépôt vide : **uploading an existing file**, puis glisser **tout le contenu** du dossier (les fichiers et les dossiers `docs` et `tests`), puis **Commit changes**.
Le fichier `.gitignore` commence par un point : sous Windows, il faut parfois afficher les fichiers cachés pour le voir et le glisser.

### Option B : avec Claude Code

Ouvrir un terminal dans le dossier, lancer `claude`, puis lui demander :

> Initialise git dans ce dossier, fais un premier commit et pousse-le sur mon dépôt GitHub privé inventaire-legumiere.

Claude Code lit automatiquement `CLAUDE.md`, qui lui donne tout le contexte du projet.

## 3. Travailler ensuite avec Claude Code

Exemples de demandes :

- « Ouvre docs/Inventaire_ecran_par_ecran.pdf et propose une réorganisation des onglets. »
- « Ajoute l’enregistrement des données dans Firebase. »
- « Lance les tests et corrige ce qui ne passe pas. »

Après chaque modification : ouvrir `index.html` dans le navigateur pour vérifier, puis demander à Claude Code de faire un commit et de pousser sur GitHub.

## Règles à garder

- Le dépôt reste **privé** (prix d’emballages, stock frigo).
- **Jamais de clé API ni de mot de passe** dans les fichiers du dépôt.
- Le **Suivi des étiquettes** a son propre projet : ne pas le mettre dans ce dépôt.
