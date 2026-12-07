# Étape 0 — Installer l'environnement (WSL + VS Code + uv + Git)

**Objectif** : un environnement Linux reproductible, piloté depuis VS Code sous Windows.
**Durée estimée** : 45 min.

## 0.1 Pourquoi WSL et pas Windows directement ?

| Option | Pour | Contre | Décision |
|---|---|---|---|
| Python sous Windows | rien à installer de plus | chemins `\`, encodages, outils data pensés pour Linux | non |
| **WSL 2 (Ubuntu)** | vrai Linux, même environnement que la CI et que la plupart des serveurs data | deux systèmes de fichiers à comprendre | **oui** |
| Docker | isolation totale | une couche de plus à apprendre maintenant | plus tard |

Règle d'or : **travaille dans le système de fichiers Linux** (`~/projets/...`), pas dans
`/mnt/c/...`. Les accès disque croisés Windows ↔ Linux sont beaucoup plus lents et
posent des problèmes de droits. On ne passera par `/mnt/c` que pour donner les fichiers
à Power BI (étape 7).

## 0.2 Vérifier WSL

Dans PowerShell (Windows) :

```powershell
wsl --list --verbose     # la colonne VERSION doit afficher 2
```

Si WSL n'est pas installé : `wsl --install` (puis redémarrer). Ubuntu est la distribution
par défaut.

## 0.3 Outils de base dans Ubuntu (terminal WSL)

```bash
sudo apt update && sudo apt install -y git make curl
git --version && make --version | head -1
```

Identité Git (une seule fois) :

```bash
git config --global user.name "Prénom Nom"
git config --global user.email "ton.email@exemple.fr"
git config --global init.defaultBranch main
git config --global core.autocrlf input   # fins de ligne Linux dans le dépôt
```

## 0.4 uv : gestionnaire de Python et de dépendances

Installation officielle (Astral) :

```bash
curl -LsSf https://astral.sh/uv/install.sh | sh
# ouvre un nouveau terminal, puis :
uv --version
```

**Pourquoi uv plutôt que `python -m venv` + `pip` ?**

| Besoin | pip + venv | uv |
|---|---|---|
| Installer la bonne version de Python | à faire soi-même | `uv` la télécharge (lit `.python-version`) |
| Figer les versions exactes | `pip freeze` manuel | `uv.lock` automatique |
| Recréer l'environnement à l'identique | approximatif | `uv sync --locked` |
| Vitesse | correcte | très rapide |

Le fichier `uv.lock` est **versionné dans Git** : toi, la CI et un recruteur qui clone le
dépôt obtenez exactement les mêmes versions (DuckDB 2.0.1, PyYAML, pytest, ruff).

## 0.5 VS Code relié à WSL

1. Installe VS Code **sous Windows**.
2. Installe l'extension **WSL** (`ms-vscode-remote.remote-wsl`).
3. Depuis le terminal WSL, dans le dossier du projet : `code .`
   La barre d'état (en bas à gauche) affiche « WSL: Ubuntu » : VS Code exécute tout côté Linux.
4. VS Code propose d'installer les extensions recommandées du dépôt
   (`.vscode/extensions.json`) : Python, Ruff, YAML, Rainbow CSV. Accepte.

`.vscode/settings.json` sélectionne automatiquement `.venv/bin/python`, active pytest
dans l'onglet *Testing* et formate le code à l'enregistrement avec Ruff.

## 0.6 Récupérer le projet

Le projet t'est livré sous forme de *bundle* Git (un dépôt complet, historique compris,
dans un seul fichier). Copie `crm-sirene-data-product.bundle` dans WSL puis :

```bash
mkdir -p ~/projets && cd ~/projets
cp /mnt/c/Users/<toi>/Downloads/crm-sirene-data-product.bundle .
git clone crm-sirene-data-product.bundle crm-sirene-data-product
cd crm-sirene-data-product
git log --oneline --decorate      # 9 commits, un tag par étape
make installer && make tests
code .
```

## 0.7 Publier sur GitHub (recommandé : c'est ta vitrine)

1. Crée une clé SSH et ajoute-la à GitHub (Settings → SSH and GPG keys) :
   ```bash
   ssh-keygen -t ed25519 -C "ton.email@exemple.fr"
   cat ~/.ssh/id_ed25519.pub     # à copier dans GitHub
   ssh -T git@github.com          # test
   ```
2. Crée sur GitHub un dépôt **vide** `crm-sirene-data-product` (sans README).
3. Remplace la source « bundle » par GitHub et pousse branches et tags :
   ```bash
   git remote set-url origin git@github.com:<ton-compte>/crm-sirene-data-product.git
   git push -u origin main --tags
   ```
4. L'onglet *Actions* de GitHub lance la CI (étape 6) à chaque push.

## 0.8 Deux façons de suivre le parcours

- **Lecture guidée** : pour chaque étape, lis le document puis le commit :
  `git show etape-04 --stat` puis `git diff etape-03 etape-04 -- sql/`.
- **Refaire soi-même** (recommandé pour apprendre) :
  ```bash
  git switch -c mon-parcours etape-01     # tu repars de la fin de l'étape 1
  # tu écris l'étape 2 toi-même, puis tu compares avec la correction :
  git diff etape-02 -- sql/01_staging.sql
  ```

✅ **Fin d'étape** : `make installer` fonctionne et `uv run crm-sirene --help` liste les commandes.
Sur la version finale du dépôt (`main`), `make tests` affiche les 36 tests au vert.
