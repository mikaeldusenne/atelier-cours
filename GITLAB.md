# Déposer un cours sur GitLab

Le modèle GitLab CI reconstruit un **fichier HTML téléchargeable** à chaque envoi du cours. La mise en ligne sur GitLab Pages reste facultative et demande une action distincte. L’outil lui-même peut rester hébergé sur GitHub.

## 1. Préparer le dossier du cours

Depuis le dossier de travail du [démarrage](README.md), activez l’environnement avec `. .venv/bin/activate`.

- **Nouveau cours** — Créez-le avec `atelier-cours init atlas --langue fr --gitlab`. Cette option ajoute le modèle de CI et le dossier `outils/`.
- **Cours existant** — Placez le [modèle de pipeline](src/atelier_cours/modeles/gitlab-ci.yml) dans `atlas/.gitlab-ci.yml`. Vérifiez les exclusions du [modèle Git](src/atelier_cours/modeles/gitignore) dans `atlas/.gitignore`. Si vous avez déjà un pipeline ou des exclusions, intégrez les règles utiles sans écraser vos fichiers.

Téléchargez la même version de l’outil que celle utilisée en local. Pour la version 0.4.0, exécutez ces commandes.

```sh
python -m pip download --no-deps --dest atlas/outils https://github.com/mikaeldusenne/atelier-cours/releases/download/v0.4.0/atelier_cours-0.4.0-py3-none-any.whl
cd atlas
atelier-cours check
atelier-cours export
```

Si vous utilisez l’éditeur de la [version de développement](README.md#travailler-sur-loutil), remplacez la commande `pip download` par `python -m pip wheel --no-deps ./atelier-cours -w atlas/outils` depuis le dossier de travail. Le pipeline exporte toujours le lecteur en lecture seule.

Conservez une seule roue `outils/atelier_cours-*.whl`. Le runner installe l’outil depuis ce fichier et ses dépendances depuis son index Python. Il n’a pas besoin d’accéder au dépôt de l’outil.

## 2. Vérifier ce qui va partir

Pour un nouveau dépôt, créez un [projet GitLab vide](https://docs.gitlab.com/user/project/#create-a-blank-project), privé, sans README. Dans le dossier `atlas`, vérifiez les fichiers avant le premier envoi.

```sh
git init -b main
git check-ignore notes/fr.md lecture.html
git add -- .gitignore .gitlab-ci.yml LIRE.md cours.toml fr.md outils/atelier_cours-*.whl
git diff --cached --name-only
git ls-files -- notes/
```

La commande `git check-ignore` doit indiquer les deux chemins. La dernière commande ne doit rien afficher. Ajoutez précisément les autres langues et illustrations nécessaires, par exemple `git add -- en.md medias/carte.png`. Relisez le contenu, les liens et les métadonnées des images. Ne versionnez aucune note privée, adresse de revue, sélection ni donnée d’accès.

Si le cours est déjà sous Git, gardez son historique et son dépôt distant. Un fichier déjà suivi reste suivi malgré `.gitignore`. En cas de note déjà envoyée, interrompez la diffusion et vérifiez les accès ainsi que l’historique avant de continuer.

## 3. Envoyer les sources

Dans le nouveau dépôt local, collez l’adresse SSH du **projet du cours** à l’invite. Pour un dépôt existant, vérifiez la destination déjà configurée et utilisez son processus habituel de revue.

```sh
git commit -m "Créer le cours de cartographie"
printf 'Adresse SSH du dépôt GitLab du cours > '
read -r origine
git remote add origin "$origine"
git push -u origin main
```

Dans **Build → Pipelines**, ouvrez le pipeline du commit envoyé. Le job `export` refuse les notes présentes dans la copie du runner, vérifie les sources et génère `diffusion/index.html`. Ce refus intervient après le push. La vérification locale reste indispensable.

Téléchargez l’[artefact](https://docs.gitlab.com/ci/jobs/job_artifacts/) du job, décompressez-le et ouvrez `index.html`. C’est le seul fichier à remettre aux participants. Le modèle limite le téléchargement depuis l’interface et l’API aux rôles Developer et supérieurs.

Pour une correction ultérieure, exécutez `atelier-cours check`, ajoutez uniquement les fichiers concernés, relisez `git diff --cached`, puis faites un commit et un push. Sur une branche avec demande de fusion ouverte, consultez le [pipeline de la demande](https://docs.gitlab.com/ci/yaml/workflow/).

## 4. En option, utiliser GitLab Pages

La confidentialité du dépôt ne suffit pas à garantir celle du site. Le modèle cible GitLab 17.10 ou plus récent avec [Pages](https://docs.gitlab.com/user/project/pages/) activé.

1. Demandez à l’administrateur si le [contrôle d’accès Pages](https://docs.gitlab.com/user/project/pages/pages_access_control/) est disponible. Pour une diffusion interne, vérifiez **Settings → General → Visibility, project features, permissions → Pages → Only project members**. Si la restriction attendue est indisponible, restez au fichier téléchargeable.
2. Après validation du public visé, définissez la [variable du projet](https://docs.gitlab.com/ci/variables/) `ATELIER_PAGES` à `oui` dans **Settings → CI/CD → Variables**. Lancez un nouveau pipeline sur la branche par défaut.
3. Vérifiez le HTML du job `export`. Lancez et confirmez le job manuel `publier`. Il crée un dossier neuf et y copie le seul `public/index.html`. Le job étant facultatif, vérifiez son résultat propre.
4. Trouvez l’adresse dans **Deploy → Pages**. Vérifiez l’accès dans une fenêtre déconnectée avant de diffuser le lien. Pour un cours interne, la lecture doit exiger une connexion.

Retirer la variable désactive les prochains jobs de publication. Cela ne retire pas un site déjà en ligne. Gérez les déploiements existants dans **Deploy → Pages**.

## Pipeline du dépôt de l’outil

Pour une copie de l’outil hébergée sur GitLab, le [pipeline de l’outil](.gitlab-ci.yml) ne déploie aucun site. Il contrôle les sources sous Python 3.11, vérifie la syntaxe JavaScript avec Node 22, construit la roue sous Python 3.14 et la réinstalle dans un environnement neuf. Il génère ensuite l’exemple photo et vérifie l’initialisation d’un cours trilingue. Les jobs `roue` et `exemple` fournissent séparément le paquet et le lecteur de démonstration.

Les deux pipelines supposent un runner disponible pour les jobs sans étiquette. Avec un exécuteur Docker, les images doivent être accessibles et l’index Python doit être joignable. Un exécuteur shell utilise les programmes installés sur le runner. Pour contrôler le YAML sur votre instance, utilisez [CI Lint](https://docs.gitlab.com/ci/yaml/lint/).

| Symptôme | Action |
|---|---|
| Pipeline en attente | Vérifiez les runners du projet dans **Settings → CI/CD → Runners** et leur accès à la branche. |
| Roue absente ou en double | Gardez un seul paquet de l’outil dans `outils/` et vérifiez `git ls-files outils/`. |
| Import impossible | Vérifiez la version Python, le module `venv` et l’accès à l’index de paquets. |
| Job `publier` absent | Vérifiez la branche par défaut et la valeur exacte `oui` dans un nouveau pipeline. |
| Artefact expiré | Relancez le pipeline du commit à diffuser, puis vérifiez de nouveau le HTML. |
