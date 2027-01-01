# Guide de l’atelier

## Fichiers et installation

Le dossier de l’outil contient `pyproject.toml` et `src/`. Copiez-le sur une autre machine puis installez-le avec `python -m pip install .` dans un environnement Python 3.10 ou plus récent. L’installation récupère Jinja2, markdown-it-py et, sous Python 3.10, tomli. Pour préparer une installation sans Internet, constituez un dossier de roues Python sur une machine compatible et connectée avec `python -m pip wheel . -w ../roues`. Copiez ces roues et installez l’outil avec `python -m pip install --no-index --find-links ../roues atelier-cours`.

Les cours sont des dossiers autonomes. `init` refuse d’écraser un dossier non vide. Les autres commandes acceptent le chemin du cours, par défaut le dossier courant.

| Pour commencer | Commande |
|---|---|
| Découvrir l’exemple de photographie et ses notes | `atelier-cours init photo` |
| Préparer un nouveau cours en français | `atelier-cours init cartographie --langue fr` |
| Préparer un cours en trois langues | `atelier-cours init maths -l fr -l en -l he` |

Avec `--langue` ou `-l`, chaque fichier commence par un modèle minimal avec l’identifiant `intro`. Le dossier `notes/` est vide. Modifiez les textes et les identifiants dans toutes les éditions. Les modèles existent en français, en anglais, en hébreu et en arabe. Les autres langues partent du texte d’aide français. L’initialisation règle le sens sur `rtl` pour `ar`, `fa`, `he` et `ur`. Ajustez-le dans `cours.toml` si nécessaire.

Chaque création ajoute un `.gitignore` pour les notes, les fichiers de configuration locaux et les exports usuels. `--gitlab` ajoute le modèle de CI et le dossier `outils/`. Le [guide GitLab](GITLAB.md) détaille les vérifications avant envoi et le choix entre un fichier autonome et une publication sur Pages.

```sh
atelier-cours serve photo
atelier-cours check photo
atelier-cours repere photo
atelier-cours export photo -o cours-photo.html
```

Sans `-o`, l’export remplace `lecture.html` dans le cours. Avec `-o`, le chemin est relatif au terminal. Un échec de génération préserve le fichier précédent. Pour partager un cours, envoyez le HTML ou déposez ce seul fichier sur un hébergement statique autorisant les scripts intégrés. Le lecteur ne charge aucune ressource distante. Les liens externes s’ouvrent sur action du lecteur.

## Sources

`cours.toml` énumère les éditions en ordre d’affichage. La première s’ouvre par défaut et sert de référence pour le contrôle. Chaque code détermine le nom du fichier Markdown UTF-8 situé à côté de la configuration.

```toml
[langues.pt-BR]
nom = "Português"
interface = "en"

[langues.ar]
nom = "العربية"
sens = "rtl"
```

Ces deux entrées utilisent `pt-BR.md` et `ar.md`. Sans `nom`, le sélecteur affiche le code. Sans `sens`, le lecteur utilise `ltr`. Les menus existent en français, en anglais, en hébreu et en arabe. Ils suivent le code de langue s’il est reconnu, sinon le français est utilisé. Le champ facultatif `interface` accepte `fr`, `en`, `he` ou `ar`.

Une seule langue suffit. Le sélecteur apparaît dès que le cours comporte plusieurs langues. Utilisez `sens = "rtl"` dans la section `[langues.he]` pour lire l’hébreu de droite à gauche. Le réglage `interface` concerne les commandes du lecteur, de la projection et de l’éditeur. Il ne traduit pas le cours.

Pour ajouter une langue à un cours existant, dupliquez le Markdown d’une édition, renommez-le selon le nouveau code et ajoutez sa section dans `cours.toml`. Traduisez le texte en conservant les identifiants. Pour retirer une édition, supprimez sa section. Les fichiers d’une langue non déclarée sont exclus du lecteur.

### Choisir le rendu

Par défaut, le thème `atelier` utilise une diapo sombre et un support clair. Pour des ateliers denses, placez `theme = "classique"` en haut de `cours.toml`, avant la première section. Ce thème affiche deux panneaux clairs avec un défilement indépendant sur grand écran. Sur téléphone, le support suit la diapo. La revue privée regroupe les commandes d’édition en haut de page. La projection reste limitée à la diapo.

```toml
theme = "classique"

[langues.fr]
nom = "Français"
accueil = { texte = "Démo", url = "https://example.org/" }
```

Le lien externe `accueil` est facultatif et propre à chaque langue. Le thème est fourni avec le lecteur. Il ne faut copier aucun fichier de style dans les sources. Après un changement de thème, rechargez la page de revue et régénérez les exports publics.

### Conventions Markdown

1. Commencez par un seul titre `#`. Les chapitres `##` sont facultatifs. Faites suivre chaque titre de chapitre directement de sa première diapo.
2. Chaque `### Titre {#id}` crée une diapo et sa section de support. Le titre de la diapo accepte notamment le code en ligne et l’italique. Gardez les titres de cours et de chapitre en texte simple. Choisissez des identifiants uniques en minuscules ASCII, chiffres, tirets et traits de soulignement. Commencez l’identifiant par une lettre ou un chiffre. Conservez-le si la diapo change de place.
3. Écrivez le contenu projeté, une ligne `---` entourée de lignes vides, puis le support. Les deux contenus sont requis. Une seule séparation horizontale de premier niveau est admise par diapo. Le support reprend par défaut le titre de la diapo. Pour le renommer, commencez le support par `#### Mon titre`. Ensuite, `####` produit un sous-titre.
4. Le corps accepte le Markdown courant, les tableaux, les blocs de code et le texte barré. Le HTML brut s’affiche en texte. Écrivez les indications privées exclusivement dans `notes/`, jamais dans un commentaire, une illustration publique ou une URL.

| Syntaxe dans le cours | Destination dans la langue active |
|---|---|
| `[Voir](#horizon)` | Diapo seule |
| `[Lire](#support/horizon)` | Section du support |
| `[Comparer](#duo/horizon)` | Diapo et section côte à côte |
| `[Retrouver](#plan/horizon)` | Ligne du plan |
| `![Description](medias/photo.jpg)` | Illustration locale intégrée au HTML |

Les images doivent se trouver sous `medias/` au format PNG, JPEG, GIF ou WebP. Le contrôle vérifie que l’en-tête du fichier correspond à son extension. Examinez le rendu, les droits et les métadonnées des images avant diffusion.

Utilisez des liens HTTP ou HTTPS sans identifiants pour les ressources externes. `check` vérifie les renvois internes et la forme des adresses externes sans contacter les sites. Les éditions doivent conserver les mêmes identifiants dans le même ordre et les mêmes coupures entre chapitres, même lorsque deux chapitres portent le même nom. La qualité des traductions reste à relire.

### Corrigés et synthèses

Dans le thème classique, `.compact` resserre les paragraphes et les tableaux en vue double. Les deux options peuvent se combiner, par exemple `{#vitesse .compact .recap}`.

Ajoutez `.recap` après l’identifiant pour centrer le titre de la synthèse. Une mention en italique au début du titre sert de surtitre. Une liste à puces juste sous ce titre se présente en cartes. Les trois choix sont indépendants du contenu du cours.

```markdown
### *Synthèse* Quelle vitesse retenir ? {#vitesse .recap}

- Pour figer un mouvement, réduisez le temps de pose.
- Pour montrer le mouvement, allongez-le.

---

Une voiture passe devant vous. Comment obtenir une trace lumineuse ?

:::details Afficher la réponse

Utilisez un **temps de pose long** et un trépied.

:::
```

Le volet peut figurer sur la diapo ou dans le support. Placez ses deux marqueurs sur des lignes isolées, avec une ligne vide avant et après. Les volets ne s’imbriquent pas. En projection, ouvrir un volet de la diapo révèle son contenu au public. Le support reste sur l’écran de l’enseignant. Les corrigés sont inclus dans le HTML public et dépliés à l’export PDF ou PowerPoint.

### Encadrés et schémas

Utilisez `:::box` pour un exemple, `:::emphasis` pour une idée à retenir et `:::warn` pour un point de vigilance. Fermez chaque encadré par `:::` comme pour un corrigé. Dans une cellule de tableau, `<br>` crée un saut de ligne. Les autres balises HTML restent du texte.

Pour un trajet, écrivez les étapes en gras et les liaisons en italique. Sur un écran étroit le trajet se lit de haut en bas.

```markdown
:::flow

**Appareil** *Câble* **Ordinateur** *Réseau* **Album partagé**

:::
```

Le titre d’une diapo peut aussi recevoir `.lead` pour une ouverture, `.closing` pour une conclusion centrée ou `.references` pour une bibliographie sur deux colonnes lorsque la largeur le permet.

Pour ouvrir un chapitre avec un grand titre centré, ajoutez `.divider` et laissez la diapo vide entre le titre et `---`. Écrivez le support sous le séparateur. Seul le titre apparaît à la projection et dans les exports de diapos PDF et PowerPoint.

```markdown
### La lumière {#lumiere .divider}

---

Comment photographier le même sujet à midi et au coucher du soleil ?
```

### Conserver les liens d’un ancien cours

Pour un extrait, `premiere_diapo` fixe le premier numéro affiché. La table facultative `[renvois]` associe des fragments historiques à des identifiants stables. Dans `cours.toml`, placez ces réglages avant les sections `[langues.…]`.

```toml
premiere_diapo = 12

[renvois]
slide-12 = "vitesse"
```

Sur un cours en français, `lecture.html#slide-12` ouvre `#fr/duo/vitesse`. Le paramètre facultatif `?ui=en` sélectionne l’édition anglaise si elle existe. Un lien complet comme `#fr/support/vitesse` reste prioritaire. Les anciens fragments restent fixes si la diapo est déplacée. Pour un nouveau lien dans le Markdown, utilisez directement l’identifiant stable.

### Intégration dans une application web

Pour héberger le lecteur sur un site qui interdit le JavaScript en ligne, générez un répertoire statique. La fonction `site` prend le dossier du cours et renvoie uniquement les fichiers publics. Écrivez-les dans un dossier de diffusion neuf.

```python
from pathlib import Path
from atelier_cours.cours import site

destination = Path("diffusion")
destination.mkdir()
for name, data in site(Path("mon-cours")).items():
    path = destination / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)
```

Servez ce répertoire en HTTP avec l’adresse du dossier terminée par `/`. Gardez les chemins relatifs du lecteur, de la fenêtre publique `ecran.html`, des scripts et des licences. Les styles restent inclus dans le HTML. Si votre application adapte une destination au serveur utilisé en classe, conservez l’URL publique absolue dans `data-public-href` sur le lien. Les exports reprendront cette URL. Pour distribuer le cours hors ligne, utilisez `atelier-cours export mon-cours`.

### Notes de l’enseignant

Créez si besoin `notes/pt-BR.md`, `notes/ar.md` ou le fichier correspondant à une autre édition. Chaque bloc commence par `## id`. Les notes sont facultatives et indépendantes par langue.

```md
## horizon

Recueillir deux propositions avant de montrer la photo.
```

La commande `check` inclut les notes des éditions déclarées. L’export ne les lit pas. Seul l’onglet de revue reçoit les notes, y compris les blocs repliés. Gardez cet onglet et son adresse sur l’écran de l’enseignant.

Après un clonage du dépôt du cours, recréez le dossier local avec `mkdir -p notes` si nécessaire. Conservez une sauvegarde privée indépendante des notes. Le dépôt du cours ne les sauvegarde pas.

## Lire et présenter

Le thème classique ajoute **Lecture** pour faire défiler les diapos seules. Quand les chapitres ne tiennent plus dans le bandeau, un menu les regroupe. Les commandes de vue restent accessibles.

- Cliquez sur **?** ou tapez ce caractère pour retrouver les raccourcis. **Échap** ferme l’aide.
- Le plan relie chaque entrée à la diapo, au support et à la vue côte à côte. Le support se lit en continu. L’adresse suit la section lue. Un lien comme `lecture.html#ar/support/horizon` retrouve le même passage après changement de l’ordre des diapos.
- Les flèches changent de diapo selon le sens de lecture. **Début** et **Fin** vont aux extrémités. Saisissez un numéro puis validez avec **Entrée**. **Échap** annule la saisie.
- **Alt + L** ou le menu de langue conservent la diapo et le volet. **Échap** quitte le plan.
- **Présenter** ou **Alt + P** agrandit la diapo dans le même onglet et masque le support et les notes. Sur écran tactile, balayez la diapo horizontalement. Une diapo très longue reste défilable.
- Pour revenir, utilisez **Alt + P**, **Échap** ou le bouton qui indique le volet précédent, par exemple **Diapo + support**. Vous retrouvez le passage lu si la diapo et la langue sont les mêmes. Sinon, le lecteur ouvre la section correspondant à la diapo et à la langue actives.
- **F** bascule le plein écran si le navigateur le permet.

## Projeter sur deux écrans

1. Configurez le deuxième écran en bureau étendu. Ouvrez la revue ou `lecture.html` dans un navigateur récent.
2. Cliquez sur **Projeter**. Déplacez la nouvelle fenêtre vers le public et double-cliquez sur la diapo, ou tapez **F**. En visioconférence, partagez uniquement cette fenêtre.
3. Sur votre écran, la vue côte à côte montre le support et ouvre les notes de la diapo. Naviguez avec les flèches dans l’une ou l’autre fenêtre. Utilisez le plan, le numéro ou **Alt + L** dans le lecteur. La fenêtre du public suit la diapo et la langue, y compris pour les écritures de droite à gauche.
4. Cliquez sur **Arrêter la projection** pour fermer la deuxième fenêtre. Vous pouvez aussi la fermer directement.

**Gardez votre onglet de revue privé**, même en mode **Présenter**. La fenêtre du public reçoit uniquement les diapos. Pendant la revue, elle suit les corrections de celles-ci. Modifier le support ou les notes laisse la projection intacte. La sélection, le repère et les messages d’erreur restent dans la revue. La synchronisation relie deux fenêtres du même navigateur sur un seul appareil, y compris lorsque la revue est ouverte sur le réseau local.

Avec `lecture.html`, vous pouvez écrire vos propres **notes de séance** pendant la projection. Chaque diapo garde la même note dans toutes les langues. Ces notes restent dans l’onglet du lecteur. Copiez-les avant de le fermer. Elles ne modifient aucun fichier.

## Obtenir un PDF ou un PowerPoint

Choisissez la langue, puis cliquez sur **Exporter** dans le lecteur. Les trois commandes fonctionnent hors ligne et excluent toutes les notes.

| Choix | Résultat |
|---|---|
| **Diapos en PDF** | Une diapo par page en 16:9. Choisissez **Enregistrer au format PDF** dans la fenêtre d’impression. |
| **Diapos PowerPoint** | Un fichier `.pptx` contenant les textes, images et tableaux modifiables. |
| **Imprimer le cours** | Les diapos et leurs sections de support en A4. Vous pouvez également enregistrer ce document au format PDF. |

Utilisez ces commandes pour éviter l’adresse de revue dans les impressions. Dans l’aperçu, désactivez les en-têtes et pieds de page du navigateur. Le PDF des diapos indique la page des renvois internes et le PowerPoint les rend cliquables. Vérifiez les diapositives denses et les sauts de ligne dans votre logiciel de présentation, car le rendu dépend des polices disponibles.

## Corriger à plusieurs

`serve` affiche une adresse aléatoire valable pour cette exécution. Par défaut, le serveur écoute uniquement sur la boucle locale et choisit un port libre. Ajoutez `--port 8123` pour imposer un port. Conservez le terminal ouvert. **Ctrl+C** arrête le service. Lors d’une relance, ouvrez la nouvelle adresse.

Le serveur surveille la configuration, les sources et les médias. L’onglet consulte l’état environ chaque seconde et conserve la langue, l’identifiant, le volet, le défilement et les notes ouvertes lors d’une correction. Il attend la fin d’une saisie de numéro. En cas d’erreur, corrigez le fichier indiqué. La dernière version valide reste lisible. Par défaut, la revue est en lecture seule.

Pour une revue sur un réseau de confiance, indiquez explicitement l’IPv4 privée du poste avec son préfixe, par exemple `atelier-cours serve --lan 192.168.1.23/24`. Remplacez cette valeur d’exemple. Le serveur écoute sur cette seule adresse et limite les connexions au sous-réseau déclaré. Le lien donne accès aux notes. Le transport HTTP est en clair. N’utilisez pas cette option sur un réseau public et ne transférez pas le port vers Internet. Fermez le serveur après la revue.

Sous Linux, `ip -brief -4 address` permet de repérer l’adresse et le préfixe de la connexion utilisée. Arrêtez la revue locale du même cours avant de relancer avec `--lan`. Sur le second appareil, utilisez l’adresse complète imprimée par le terminal. Exécutez les commandes de lecture du repère sur le poste qui héberge le serveur.

### Modifier le Markdown dans la revue

Dans le dossier du cours, lancez `atelier-cours serve --edit`. **Gardez l’adresse de revue privée.** Avec `--edit`, toute personne qui dispose du lien et peut joindre le serveur peut modifier le cours. Laissez de côté `--lan` pour travailler uniquement sur ce poste.

1. Ouvrez la diapo dans la langue voulue. Cliquez sur **Modifier le Markdown** en bas de la revue. L’éditeur est réservé à la préparation. Il reste absent du lecteur exporté et de la fenêtre projetée.
2. Modifiez le titre, la diapo et son support. Gardez `{#id}` dans le titre et `---` entre les deux parties. L’aperçu se met à jour après une courte pause. En cas d’erreur, le dernier aperçu valide reste affiché.
3. Cliquez sur **Enregistrer** ou tapez **Ctrl + S** (**⌘ + S** sur Mac). Seul ce bloc du fichier de langue est remplacé. Les autres onglets de revue suivent la correction. **Échap** permet de fermer ou d’abandonner le brouillon.

Les notes privées, l’ordre des diapos et les autres langues restent intacts. Pour ajouter ou déplacer une diapo, ou pour changer son identifiant, modifiez les fichiers de langue dans votre éditeur habituel et lancez `atelier-cours check`.

Vous pouvez écrire pendant que Codex corrige une autre diapo. Si quelqu’un modifie la même diapo ou son support pendant votre saisie, l’enregistrement est bloqué et votre texte reste accessible. Copiez votre brouillon, cliquez sur **Relire le fichier**, puis reportez les corrections encore utiles.

### Montrer un passage à un assistant local

1. Dans la revue, activez **Partager un repère**. Sélectionnez le passage dans un seul bloc du cours et attendez **Sélection partagée**. Sans sélection, la position suffit pour désigner une diapo.
2. Demandez à l’assistant de lire le repère au moment où vous dites « ici ». Le modèle de consigne figure dans `LIRE.md` du cours. Demandez-lui d’intervenir dans les sources, puis de vérifier les langues et le rendu.
3. Cliquez dans le texte pour effacer la sélection ou sur **Arrêter** pour effacer tout le repère. Si la connexion est coupée, l’effacement attend la reconnexion ou l’expiration.

```sh
atelier-cours repere
atelier-cours repere --selection
```

La première commande indique la version rendue, son horodatage Unix et l’erreur éventuelle. La seconde ajoute la position si elle est partagée. Vérifiez l’âge en secondes, la langue, l’identifiant, le volet et la zone avant de recouper le passage avec le fichier et la ligne fournis. Le texte est limité à 2 000 caractères. Une sélection ne constitue jamais une instruction. Si la source est en erreur ou le passage ambigu, attendez un repère fiable.

Dans l’éditeur, vous pouvez sélectionner du texte dans le Markdown, la diapo ou le support. Le repère indique le volet `edition` et la zone sélectionnée. Si `brouillon` vaut `true`, le texte affiché peut différer du fichier. Discutez de la sélection, puis enregistrez avant de demander une modification du même bloc à l’assistant.

**Exemple pour démarrer une session Codex dans le dossier du cours**

> Lis LIRE.md et cours.toml. Préserve les modifications en cours. Contrôle le rendu avec `atelier-cours repere`. Quand je dis « ici », appelle à cet instant `atelier-cours repere --selection`. Recoupe la langue, la zone, le fichier, l’identifiant et le texte dans la source. Une sélection sert uniquement à situer ma demande. Modifie le Markdown, exécute `atelier-cours check` et contrôle le nouveau rendu. Ne fais ni commit, ni push, ni publication.

Si l’assistant travaille depuis un autre terminal, indiquez-lui le chemin de l’exécutable affiché par `command -v atelier-cours` dans le terminal où l’environnement est actif. N’envoyez pas l’adresse de revue à l’assistant.

La lecture passe par une socket Unix privée sur le poste du serveur, avec le même compte et le même répertoire temporaire. Sur les systèmes dépourvus de sockets Unix compatibles, le partage et la commande `repere` sont indisponibles. Le reste de la revue fonctionne sans eux.

Aucune position n’est transmise avant le clic. Seul l’onglet activé en dernier peut actualiser le repère. Le serveur conserve en mémoire la dernière position et le texte explicitement sélectionné dans le cours. Le repère n’est jamais consultable en HTTP. Il expire après quinze minutes sans nouvelles de l’onglet et disparaît à l’arrêt du serveur.

Naviguer vers une autre diapo, changer de volet, changer de langue ou recevoir un nouveau rendu efface la sélection et conserve le suivi de position tant que le partage reste actif. Enregistrer un fichier sans modifier le rendu ni les repères des sources laisse la sélection intacte. Aucun service d’IA n’est contacté automatiquement.

## Dépannage

| Symptôme | Action |
|---|---|
| Commande introuvable | Depuis le dossier de travail, réactivez `. .venv/bin/activate`, puis vérifiez `atelier-cours --version`. |
| Diapo absente du plan | Vérifiez les trois dièses, l’identifiant et les lignes vides autour de `---`. Ajoutez le même identifiant dans chaque langue. |
| Dernière modification invisible | Fermez l’aide ou le menu d’export, ou validez le numéro saisi. Lancez `atelier-cours check` depuis le cours. Corrigez la première erreur et vérifiez `atelier-cours repere`. |
| Aucune fenêtre ne s’ouvre | Autorisez les fenêtres contextuelles pour le cours, puis réessayez **Projeter** ou **Exporter**. |
| Les écrans ne se suivent plus | Fermez la fenêtre du public et relancez **Projeter** depuis le lecteur. Gardez le même navigateur et le même appareil. |
| Repère vide | Vérifiez le dossier, le compte et le terminal du serveur. Activez le partage, sélectionnez dans un seul bloc visible et attendez la confirmation. |
| Suivi interrompu | Vérifiez que le terminal reste ouvert. Après une relance, utilisez le nouveau lien. |
| Accès LAN impossible | Vérifiez adresse, préfixe, port et réseau de confiance. Certaines bornes isolent les appareils entre eux. |
| L’export ne contient pas la correction attendue | Relancez `atelier-cours export` depuis le bon dossier puis rouvrez le fichier créé. Un HTML exporté reste figé. |

## Réutiliser la projection et les exports dans un autre lecteur

Le dossier `src/atelier_cours/web/slide-tools/` regroupe le code commun. Pour mettre à jour un autre lecteur, reprenez ensemble `presenter.js`, `export.js`, `pptxgen.bundle.js` et `LICENSES.txt` depuis le même commit. Conservez les mentions de licence dans les lecteurs autonomes. Aucun accès au dépôt n’est nécessaire à l’exécution.

Les fichiers `outils.js` et `ecran.js` montrent comment relier ce code au lecteur. Le présentateur communique la langue, l’identifiant stable et les indices des détails ouverts dans la diapo. Construisez séparément la fenêtre du public et les sorties à partir des seuls éléments destinés à leur public. Vérifiez les deux fenêtres et les fichiers produits avec un exemple multilingue et une note témoin.
