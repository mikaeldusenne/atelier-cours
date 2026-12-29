"""Interface en ligne de commande."""

import argparse
import json
import shutil
import sys
import tempfile
from importlib.metadata import PackageNotFoundError, version
from pathlib import Path

from .cours import load, page, validate_languages
from .revue import repere, serve

MODELS = Path(__file__).with_name("modeles")


def starter(code):
    language = code.split("-")[0].lower()
    source = MODELS / f"{language}.md"
    direction = "rtl" if language in ("ar", "fa", "he", "ur") else "ltr"
    config = f'[langues.{code}]\nsens = "{direction}"\n'
    return config, source if source.is_file() else MODELS / "fr.md"


def init(root, languages, gitlab):
    if root.exists() and (not root.is_dir() or any(root.iterdir())):
        raise ValueError(f"{root} · choisir un dossier vide ou inexistant")
    example = Path(__file__).with_name("exemple")
    if languages:
        validate_languages(languages)
        if "lire" in map(str.lower, languages):
            raise ValueError("LIRE.md est réservé au guide de prise en main")
        models = {code: starter(code) for code in languages}
        root.mkdir(parents=True, exist_ok=True)
        config = "\n".join(section for section, _ in models.values())
        (root / "cours.toml").write_text(config, encoding="utf8")
        for code, (_, source) in models.items():
            shutil.copyfile(source, root / f"{code}.md")
        shutil.copyfile(example / "LIRE.md", root / "LIRE.md")
        (root / "notes").mkdir()
    else:
        shutil.copytree(example, root, dirs_exist_ok=True)
    (root / "medias").mkdir(exist_ok=True)
    shutil.copyfile(MODELS / "gitignore", root / ".gitignore")
    if gitlab:
        shutil.copyfile(MODELS / "gitlab-ci.yml", root / ".gitlab-ci.yml")
        (root / "outils").mkdir()
        print("GitLab · placer la roue atelier_cours-*.whl dans outils/ avant le premier push.")
    print(f"Cours créé dans {root} · lire LIRE.md")


def export(root, target, content):
    path = (target or root / "lecture.html").absolute()
    if path.suffix.lower() != ".html" or path.is_symlink():
        raise ValueError("Choisir un fichier .html ordinaire")
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=path.parent) as temp:
        output = Path(temp) / path.name
        output.write_bytes(content)
        output.replace(path)
    print(f"Lecture publique · {path}")


def arguments():
    parser = argparse.ArgumentParser(prog="atelier-cours", description="Créer et relire un cours en Markdown.")
    try:
        release = version("atelier-cours")
    except PackageNotFoundError:
        release = "(sources)"
    parser.add_argument("--version", action="version", version=f"%(prog)s {release}")
    commands = parser.add_subparsers(dest="action", required=True, title="commandes")

    def command(name, help_text):
        child = commands.add_parser(name, help=help_text, description=help_text)
        child.add_argument("dossier", type=Path, nargs="?", default=Path.cwd(), help="dossier du cours (ici par défaut)")
        return child

    create = command("init", "Créer un cours dans un dossier vide (exemple photo par défaut).")
    create.add_argument("-l", "--langue", action="append", metavar="CODE",
                        help="partir d’un modèle sans l’exemple, à répéter pour chaque langue")
    create.add_argument("--gitlab", action="store_true",
                        help="préparer la CI d’un dépôt de cours indépendant, sans push ni déploiement")
    command("check", "Contrôler le plan, les traductions, les liens, les médias et les notes.")
    read = command("repere", "Vérifier le rendu de la revue locale.")
    read.add_argument("--selection", action="store_true", help="inclure le repère explicitement partagé")
    write = command("export", "Générer le fichier HTML public autonome.")
    write.add_argument("-o", "--sortie", type=Path, help="fichier à remplacer (lecture.html dans le cours par défaut)")
    live = command("serve", "Démarrer une revue privée avec suivi des fichiers.")
    live.add_argument("--port", type=int, default=0, help="port HTTP (libre par défaut)")
    live.add_argument("--lan", metavar="IP/PRÉFIXE", help="sur un réseau de confiance, écouter sur cette IPv4 privée")
    live.add_argument("--edit", action="store_true", help="autoriser la modification du Markdown depuis la revue privée")
    return parser.parse_args()


def main():
    args = arguments()
    try:
        root = args.dossier.resolve()
        if args.action == "init":
            init(root, args.langue, args.gitlab)
        elif args.action == "repere":
            result = repere(root, args.selection)
            print(json.dumps(result, indent=2, ensure_ascii=False))
            return int(bool(result["erreur"]))
        elif not (root / "cours.toml").is_file():
            raise ValueError(f"{root} · cours.toml absent")
        elif args.action == "serve":
            serve(root, args.lan, args.port, editable=args.edit)
        elif args.action == "check":
            editions = load(root, private=True)
            count = len(editions[0].slides)
            print(f"OK · {count} diapo{'s' if count > 1 else ''} · {', '.join(e.code for e in editions)}")
        else:
            export(root, args.sortie, page(load(root)))
    except KeyboardInterrupt:
        return 130
    except (OSError, ValueError) as error:
        print(f"Erreur · {error}", file=sys.stderr)
        return 1
    return 0
