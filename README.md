# Atelier cours

Écrivez chaque diapo et son support dans le même fichier Markdown. Relisez le cours en direct avec vos notes, projetez les diapos sur un deuxième écran et distribuez un fichier HTML autonome. Le lecteur propose aussi des exports PDF et PowerPoint.

**[Ouvrir la démo en ligne](https://mikaeldusenne.github.io/atelier-cours/)** · [Télécharger le HTML pour une lecture hors ligne](https://github.com/mikaeldusenne/atelier-cours/releases/download/v0.4.0/exemple-photo.html)

Comparez la démo avec ses sources Markdown en [français](src/atelier_cours/exemple/fr.md) et en [arabe](src/atelier_cours/exemple/ar.md). Dans le lecteur, changez de langue, affichez le support ou choisissez **Projeter**.

## 1. Installer et ouvrir un premier cours

Avec Python 3.11 ou plus récent sous Linux ou macOS, ouvrez un terminal dans votre dossier de travail. Ces commandes installent la [version 0.4.0](https://github.com/mikaeldusenne/atelier-cours/releases/tag/v0.4.0) et créent un premier cours en français.

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install https://github.com/mikaeldusenne/atelier-cours/releases/download/v0.4.0/atelier_cours-0.4.0-py3-none-any.whl
atelier-cours --version
atelier-cours init atlas --langue fr
cd atlas
atelier-cours serve
```

Ouvrez l’adresse affichée et gardez-la privée. Le terminal reste ouvert pendant la revue. Les changements apportés à `fr.md` apparaissent à l’enregistrement.

Pour modifier l’exemple bilingue avec ses notes fictives, lancez `atelier-cours init photo` puis `atelier-cours serve photo` depuis votre dossier de travail.

### Préparer un cours avec la version de développement

Pour utiliser le thème clair, les corrigés dépliables et l’éditeur, installez ce dépôt avec `python -m pip install .`. Vous pouvez créer un cours en français, anglais et hébreu avec `atelier-cours init atelier -l fr -l en -l he`, ou garder une seule langue. Ajoutez `theme = "classique"` en haut de `atelier/cours.toml`, puis lancez `atelier-cours serve atelier --edit`. Le [guide](GUIDE.md#choisir-le-rendu) détaille les options, la projection et l’hébergement du lecteur.

## 2. Modifier les diapos et le support

Dans chaque fichier Markdown, `### Titre {#id}` ouvre une diapo et une ligne `---` sépare le contenu projeté du support. Dans le dossier `atlas`, remplacez le modèle de `fr.md` par ce cours et enregistrez.

```md
# Lire une carte
## Se repérer
### Où est le nord ? {#nord}

Trouvez la flèche du nord.

---

Tournez la carte pour orienter cette flèche vers le nord.
[Passez à la légende](#legende).

### Que signifie la ligne bleue ? {#legende}

Repérez une rivière.

---

Cherchez son symbole dans la légende.
[Reprenez la première consigne](#support/nord).
```

Créez `notes/fr.md` avec le texte suivant.

```md
## nord

Laisser le groupe essayer avant de montrer la boussole.
```

L’onglet affiche les corrections. **Présenter** ou **Alt + P** agrandit la diapo sur place. **Échap** ramène au volet précédent. **?** indique les raccourcis. Pour montrer un passage à Codex, suivez le [guide de revue](GUIDE.md#montrer-un-passage-à-un-assistant-local).

### Écrire à côté de la diapo

Avec la [version de développement](#travailler-sur-loutil), lancez `atelier-cours serve atlas --edit` depuis le dossier de travail. Ouvrez une diapo et cliquez sur **Modifier le Markdown**. La diapo et son support se mettent à jour pendant la saisie. **Enregistrer** écrit la correction dans le fichier de la langue active.

La version 0.4.0 et la démo en ligne restent en lecture seule. Consultez le [guide de l’éditeur](GUIDE.md#modifier-le-markdown-dans-la-revue) pour travailler à deux sur le même fichier.

## 3. Projeter et exporter

1. Cliquez sur **Projeter**. Déplacez la nouvelle fenêtre sur le deuxième écran et double-cliquez sur la diapo pour passer en plein écran.
2. Gardez le support et les notes sur votre écran. Partagez uniquement la fenêtre des diapos. Essayez les flèches dans chaque fenêtre et changez de langue depuis le lecteur.
3. Dans **Exporter**, choisissez **Diapos en PDF**, puis **Enregistrer au format PDF**, ou **Diapos PowerPoint** pour télécharger un fichier modifiable. **Imprimer le cours** inclut le support. Les trois sorties excluent les notes.

Ces commandes fonctionnent aussi dans le [lecteur hors ligne](GUIDE.md#projeter-sur-deux-écrans).

## 4. Diffuser le lecteur

Arrêtez la revue avec **Ctrl+C**. Dans le même terminal, vérifiez puis exportez.

```sh
atelier-cours check
atelier-cours export
```

**Distribuez uniquement `lecture.html`.** Ouvrez-le hors ligne, vérifiez les deux renvois et imprimez-le si besoin. Le texte des fichiers de langue et les médias intégrés sont publics.

Pour reprendre depuis votre dossier de travail, lancez `.venv/bin/atelier-cours serve atlas`.

[Guide de rédaction, traduction, revue et dépannage](GUIDE.md) · [Envoyer un cours dans GitLab et choisir sa diffusion](GITLAB.md)

## Travailler sur l’outil

Gardez vos cours dans des dossiers séparés du code de l’atelier. Depuis le dossier de travail et avec l’environnement virtuel actif, lancez ces commandes pour utiliser les sources.

```sh
git clone https://github.com/mikaeldusenne/atelier-cours.git
python -m pip install -e ./atelier-cours
atelier-cours check atelier-cours/src/atelier_cours/exemple
```

Le [guide d’intégration](GUIDE.md#réutiliser-la-projection-et-les-exports-dans-un-autre-lecteur) décrit les fichiers partagés avec les autres lecteurs et les [mentions des bibliothèques embarquées](src/atelier_cours/web/slide-tools/LICENSES.txt).
