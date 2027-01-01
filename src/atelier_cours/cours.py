"""Lecture des sources, contrôles et rendu autonome."""

import re
from base64 import b64encode
from dataclasses import dataclass, replace
from hashlib import sha256
from html import escape
from itertools import accumulate
from pathlib import Path
from urllib.parse import unquote, urlsplit

try:
    import tomllib
except ModuleNotFoundError:  # Python 3.10
    import tomli as tomllib

from jinja2 import Environment, FileSystemLoader, StrictUndefined
from markdown_it import MarkdownIt
from markdown_it.token import Token

WEB = Path(__file__).with_name("web")
ID = r"[a-z0-9][a-z0-9_-]*"
HEADING = re.compile(r"(.+?)\s+\{#(" + ID + r")((?:\s+\.(?:compact|recap|lead|closing|references|divider))*)\}")
VIEWS = ("diapo", "support", "plan", "duo")
IMAGES = {".png": "png", ".jpg": "jpeg", ".jpeg": "jpeg", ".gif": "gif", ".webp": "webp"}
HEADERS = {
    "png": b"\x89PNG\r\n\x1a\n",
    "jpeg": b"\xff\xd8\xff",
    "gif": (b"GIF87a", b"GIF89a"),
    "webp": b"RIFF",
}


@dataclass(frozen=True)
class Slide:
    id: str
    chapter: str
    chapter_start: bool
    title: str
    line: int
    support_line: int
    body: str
    support: str
    heading: str
    support_heading: str
    styles: str


@dataclass(frozen=True)
class Edition:
    code: str
    name: str
    direction: str
    ui: dict
    title: str
    slides: tuple[Slide, ...]
    notes: dict
    first_number: int
    aliases: dict
    theme: str
    home: dict


def read(root, name):
    path = root / name
    resolved = path.resolve()
    if not resolved.is_relative_to(root) or not path.is_file():
        raise ValueError(f"{name} · fichier absent ou hors du cours")
    if not name.startswith("notes/") and resolved.is_relative_to(root / "notes"):
        raise ValueError(f"{name} · une source publique ne peut pas pointer vers les notes privées")
    try:
        return path.read_text(encoding="utf-8-sig")
    except UnicodeError as error:
        raise ValueError(f"{name} · utiliser l’encodage UTF-8") from error


def image(root, src):
    path = root / unquote(src)
    media = root / "medias"
    if (not src.startswith("medias/") or media.is_symlink()
            or not path.resolve().is_relative_to(media) or not path.is_file()):
        raise ValueError("image introuvable dans medias/")
    kind = IMAGES.get(path.suffix.lower())
    if not kind:
        raise ValueError("utiliser une image PNG, JPEG, GIF ou WebP")
    data = path.read_bytes()
    if not data.startswith(HEADERS[kind]) or (kind == "webp" and data[8:12] != b"WEBP"):
        raise ValueError(f"{path.name} · en-tête d’image {kind.upper()} attendu")
    return f"data:image/{kind};base64," + b64encode(data).decode("ascii")


def link(href, code, ids):
    if href.startswith("#"):
        view, separator, target = href[1:].rpartition("/")
        view = view if separator else "diapo"
        if view not in VIEWS or target not in ids:
            raise ValueError(f"renvoi inconnu {href}")
        return {"href": f"#{code}/{view}/{target}"}
    try:
        url = urlsplit(href)
        valid = url.scheme in ("https", "http") and url.hostname and url.username is None and url.port != 0
    except ValueError as error:
        raise ValueError("adresse ou port HTTP(S) incorrect") from error
    if not valid:
        raise ValueError("utiliser #id, #support/id ou une URL HTTP(S) sans identifiants")
    return {"href": href, "rel": "noopener noreferrer", "target": "_blank"}


def containers(tokens, filename):
    """Les marqueurs du premier niveau ouvrent un volet ou un encadré, sans HTML libre."""
    opened = None
    position = 0
    for i, t in enumerate(tokens):
        if t.type != "paragraph_open" or t.level:
            continue
        inline = tokens[i + 1]
        marker = inline.content
        if marker not in (":::", ":::box", ":::warn", ":::emphasis", ":::flow") and not marker.startswith(":::details "):
            continue
        line = t.map[0] + 1
        yield from tokens[position:i]
        if marker == ":::":
            if not opened or i == position:
                raise ValueError(f"{filename}:{line} · bloc vide ou fermeture sans ouverture")
            tag, _ = opened
            yield Token(f"{tag}_close", tag, -1, block=True)
            opened = None
        elif opened or "\n" in marker:
            raise ValueError(f"{filename}:{line} · isoler les marqueurs et fermer chaque bloc avant le suivant")
        elif marker.startswith(":::details "):
            opened = ("details", line)
            yield Token("details_open", "details", 1, block=True)
            yield Token("summary_open", "summary", 1)
            first, *rest = inline.children
            yield replace(inline, children=[replace(first, content=first.content.removeprefix(":::details ")), *rest])
            yield Token("summary_close", "summary", -1)
        else:
            opened = ("div", line)
            yield Token("div_open", "div", 1, attrs={"class": marker[3:]}, block=True)
        position = i + 3
    if opened:
        raise ValueError(f"{filename}:{opened[1]} · terminer le bloc par ::: sur une ligne isolée")
    yield from tokens[position:]


def render_part(parser, tokens, root, filename, code, ids, following=None):
    # Un seul lien en fin de diapo peut annoncer la suivante.
    tail = tokens[-2].children if len(tokens) >= 3 and tokens[-1].type == "paragraph_close" else ()
    transition = tail[0] if (tail and tail[0].type == "link_open" and tail[-1].type == "link_close"
                             and sum(t.type == "link_open" for t in tail) == 1) else None
    def adapt(token, line):
        if token.type in ("table_open", "fence", "code_block"):
            return replace(token, attrs={**token.attrs, "tabindex": "0"})
        if token.type == "inline":
            breaks = (child.type in ("softbreak", "hardbreak") for child in token.children)
            lines = accumulate(breaks, initial=line)
            return replace(token, children=[adapt(t, n) for t, n in zip(token.children, lines)])
        try:
            if token.type == "link_open":
                attrs = link(token.attrGet("href"), code, ids)
                if token is transition and following and attrs["href"] in (
                    f"#{code}/duo/{following}", f"#{code}/diapo/{following}"
                ):
                    attrs["rel"] = "next"
                return replace(token, attrs={**token.attrs, **attrs})
            if token.type == "image":
                if not token.content.strip():
                    raise ValueError("ajouter une description à l’image")
                src = image(root, token.attrGet("src"))
                return replace(token, attrs={**token.attrs, "src": src})
            return token
        except (ValueError, OSError) as error:
            raise ValueError(f"{filename}:{line} · {error}") from error

    parts = [adapt(t, t.map[0] + 1 if t.map else 1) for t in containers(tokens, filename)]
    return parser.renderer.render(parts, parser.options, {})


def sections(parser, text, name, tags):
    tokens = parser.parse(text)
    starts = [i for i, t in enumerate(tokens)
              if t.level == 0 and t.type == "heading_open" and t.tag in tags]
    if not starts or starts[0]:
        raise ValueError(f"{name}:1 · commencer par un titre {'#' * int(tags[0][1])}")
    for start, end in zip(starts, starts[1:] + [len(tokens)]):
        heading, title = tokens[start:start + 2]
        line = heading.map[0] + 1
        if not title.content or (heading.tag != "h3" and any(t.type != "text" for t in title.children)):
            raise ValueError(f"{name}:{line} · titre attendu en texte simple")
        yield heading.tag, title.content, line, tokens[start + 3:end]


def split_slide(tokens, where, *, divider):
    breaks = [i for i, t in enumerate(tokens) if t.type == "hr" and t.level == 0]
    if divider:
        if breaks != [0] or len(tokens) == 1:
            raise ValueError(f"{where} · pour un intertitre, placer --- juste après le titre, puis écrire le support")
        return [], tokens[1:]
    if len(breaks) != 1 or breaks[0] in (0, len(tokens) - 1):
        raise ValueError(f"{where} · séparer diapo et support par une ligne --- "
                         "entourée de lignes vides, avec du texte de chaque côté")
    index = breaks[0]
    return tokens[:index], tokens[index + 1:]


JSON_TOKENS = re.compile(
    r'(?P<string>"(?:[^"\\]|\\.)*")(?P<key>(?=\s*:))?'
    r'|(?P<number>-?\d+(?:\.\d+)?(?:[eE][+-]?\d+)?)|(?P<boolean>true|false)|(?P<null>null)'
)


def highlight(source, language, _):
    if language != "json":
        return ""
    # Préserver les espaces et les échappements du texte saisi.
    def color(match):
        return f'<span class="syntax-{match.lastgroup}">{match[0]}</span>'

    return JSON_TOKENS.sub(color, escape(source, quote=False))


def line_break(state, silent):
    """Un retour à la ligne dans une cellule Markdown, sans activer le HTML."""
    if not state.src.startswith("<br>", state.pos):
        return False
    if not silent:
        state.push("hardbreak", "br", 0)
    state.pos += 4
    return True


def markdown_parser():
    parser = MarkdownIt("commonmark", {"html": False, "highlight": highlight}).enable(["table", "strikethrough"])
    parser.inline.ruler.before("html_inline", "line_break", line_break)
    return parser


def markdown(root, code, private, text=None, *, outline=()):
    parser = markdown_parser()
    name = f"{code}.md"
    source = sections(parser, read(root, name) if text is None else text, name, ("h1", "h2", "h3"))
    tag, title, line, intro = next(source)
    if tag != "h1" or intro:
        raise ValueError(f"{name}:{line} · écrire « # Titre » puis un chapitre ou une diapo")

    chapter = ""
    entries = {}
    pending = False
    for tag, label, line, tokens in source:
        where = f"{name}:{line}"
        if tag == "h2" and not tokens and not pending:
            chapter, pending = label, True
            continue
        match = HEADING.fullmatch(label)
        if tag != "h3" or not match:
            raise ValueError(f"{where} · écrire « ### Titre {{#id}} » après le titre du chapitre")
        heading, key, styles = match.groups()
        if key in entries:
            raise ValueError(f"{where} · identifiant répété « {key} »")
        classes = styles.replace(".", "").split()
        body, support = split_slide(tokens, where, divider="divider" in classes)
        entries[key] = (chapter, pending, heading, line, body, support, " ".join(classes))
        pending = False
    if not entries or pending:
        raise ValueError(f"{name}:{line} · diapo manquante")

    # L'aperçu d'un seul bloc garde les destinations et l'ordre du cours entier.
    keys = outline or tuple(entries)
    def render(part, file=name, following=None):
        return render_part(parser, part, root, file, code, keys, following)

    following = dict(zip(keys, keys[1:]))
    def make_slide(key, group, start, heading, row, short, detail, styles):
        title_token = replace(parser.parseInline(heading)[0], map=[row - 1, row])
        plain = "".join(f"\u2066{t.content}\u2069" if code == "he" and t.type == "code_inline" else t.content
                        for t in title_token.children)
        custom = detail[0].type == "heading_open" and detail[0].tag == "h4"
        if custom and len(detail) == 3:
            raise ValueError(f"{name}:{detail[0].map[0] + 1} · ajouter le texte du support après son titre")
        title_html = render([title_token])
        return Slide(key, group, start, plain, row, detail[0].map[0] + 1,
                     render(short, following=following.get(key)), render(detail[3:] if custom else detail),
                     title_html, render([detail[1]]) if custom else title_html,
                     styles)

    slides = tuple(make_slide(key, *entry) for key, entry in entries.items())
    notes = {}
    note_file = f"notes/{name}"
    if private and (root / note_file).exists():
        for _, key, row, content in sections(parser, read(root, note_file), note_file, ("h2",)):
            if key not in entries or key in notes or not content:
                raise ValueError(f"{note_file}:{row} · vérifier la note « {key} » "
                                 "(identifiant inconnu, répété ou bloc vide)")
            notes[key] = {"line": row, "body": render(content, note_file)}
    return title, slides, notes


def validate_languages(codes):
    if len(set(map(str.lower, codes))) != len(codes):
        raise ValueError("langues en double")
    for code in codes:
        if not re.fullmatch(r"[a-zA-Z]{2,8}(?:-[a-zA-Z0-9]{1,8})*", code):
            raise ValueError(f"code de langue incorrect « {code} »")


def edition(root, code, options, interfaces, private, first_number, aliases, theme):
    where = f"cours.toml · langues.{code}"
    if not isinstance(options, dict) or set(options) - {"nom", "sens", "interface", "accueil"}:
        raise ValueError(f"{where} accepte nom, sens, interface et accueil")
    home = options.get("accueil", {})
    if "accueil" in options:
        if (not isinstance(home, dict) or set(home) != {"texte", "url"}
                or not all(isinstance(s, str) and s.strip() for s in home.values())):
            raise ValueError(f"{where}.accueil · indiquer texte et url")
        link(home["url"], code, ())
    name = options.get("nom", code)
    direction = options.get("sens", "ltr")
    ui = options.get("interface", code.split("-")[0].lower())
    if not isinstance(name, str) or not name.strip() or direction not in ("ltr", "rtl"):
        raise ValueError(f"{where} · nom non vide et sens ltr ou rtl attendus")
    if not isinstance(ui, str) or ("interface" in options and ui not in interfaces):
        raise ValueError(f"{where} · choisir une interface parmi {', '.join(interfaces)}")
    return Edition(code, name, direction, interfaces.get(ui, interfaces["fr"]),
                   *markdown(root, code, private), first_number, aliases, theme, home)


def load(root, *, private=False):
    root = root.resolve()
    try:
        config = tomllib.loads(read(root, "cours.toml"))
    except tomllib.TOMLDecodeError as error:
        raise ValueError(f"cours.toml · {error}") from error
    options = config.get("langues")
    if not isinstance(options, dict) or not options or set(config) - {"langues", "premiere_diapo", "renvois", "theme"}:
        raise ValueError("cours.toml · prévoir au moins une section [langues.fr] ou équivalente")
    theme = config.get("theme", "atelier")
    if theme not in ("atelier", "classique"):
        raise ValueError("cours.toml · choisir le thème atelier ou classique")
    first_number = config.get("premiere_diapo", 1)
    if type(first_number) is not int or first_number < 1:
        raise ValueError("cours.toml · premiere_diapo doit être un entier positif")
    aliases = config.get("renvois", {})
    try:
        validate_languages(options)
    except ValueError as error:
        raise ValueError(f"cours.toml · {error}") from error
    interfaces = tomllib.loads((WEB / "interface.toml").read_text(encoding="utf8"))
    editions = tuple(edition(root, code, opts, interfaces, private, first_number, aliases, theme)
                     for code, opts in options.items())
    first = editions[0]
    ids = {s.id for s in first.slides}
    if not isinstance(aliases, dict) or not all(
        re.fullmatch(r"[\w-]+", name) and isinstance(key, str) and key in ids for name, key in aliases.items()
    ):
        raise ValueError("cours.toml · chaque entrée de [renvois] doit relier une ancienne ancre à une diapo existante")
    for other in editions[1:]:
        for index in range(max(len(first.slides), len(other.slides))):
            a = first.slides[index] if index < len(first.slides) else None
            b = other.slides[index] if index < len(other.slides) else None
            if not a or not b or a.id != b.id:
                raise ValueError(f"{other.code}.md · diapo {index + 1} · "
                                 f"attendu {a.id if a else 'fin'} comme dans {first.code}.md, "
                                 f"trouvé {b.id if b else 'fin'}")
            if a.chapter_start != b.chapter_start:
                raise ValueError(f"{other.code}.md:{b.line} · vérifier le chapitre avant {a.id}")
    return editions


def page(editions, *, revision="", projection="", sharing=False, screen=False, editable=False, hosted=False):
    def asset(name):
        return (WEB / name).read_text(encoding="utf8")

    template = Environment(loader=FileSystemLoader(WEB), autoescape=True, undefined=StrictUndefined,
                           trim_blocks=True, lstrip_blocks=True).get_template("lecteur.html")
    # Distinguer les cours dans un onglet sans stocker d’adresse de revue.
    first = editions[0]
    key = sha256(f"{first.title}\n{first.slides[0].id}".encode()).hexdigest()[:20]
    return template.render(editions=editions, first=first, key=key, revision=revision,
                           projection=projection, sharing=sharing, screen=screen, asset=asset,
                           hosted=hosted, editable=editable and bool(projection) and not screen).encode("utf8")


def site(root):
    """Fichiers publics à servir ensemble sur un site interdisant le JavaScript en ligne."""
    editions = load(root)
    assets = ("lecteur.js", "outils.js", "dimension.js", "ecran.js", "slide-tools/presenter.js",
              "slide-tools/export.js", "slide-tools/pptxgen.bundle.js", "slide-tools/LICENSES.txt")
    return {
        "index.html": page(editions, hosted=True),
        "ecran.html": page(editions, hosted=True, screen=True),
        **{name: (WEB / name).read_bytes() for name in assets},
    }
