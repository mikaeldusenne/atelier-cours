"""Lecture des sources, contrôles et rendu autonome."""

import re
import tomllib
from base64 import b64encode
from dataclasses import dataclass, replace
from hashlib import sha256
from itertools import accumulate
from pathlib import Path
from urllib.parse import unquote, urlsplit

from jinja2 import Environment, FileSystemLoader, StrictUndefined
from markdown_it import MarkdownIt

WEB = Path(__file__).with_name("web")
ID = r"[a-z0-9][a-z0-9_-]*"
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


@dataclass(frozen=True)
class Edition:
    code: str
    name: str
    direction: str
    ui: dict
    title: str
    slides: tuple[Slide, ...]
    notes: dict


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


def render_part(parser, tokens, root, filename, code, ids):
    def adapt(token, line):
        if token.type == "inline":
            breaks = (child.type in ("softbreak", "hardbreak") for child in token.children)
            lines = accumulate(breaks, initial=line)
            return replace(token, children=[adapt(t, n) for t, n in zip(token.children, lines)])
        try:
            if token.type == "link_open":
                attrs = link(token.attrGet("href"), code, ids)
                return replace(token, attrs={**token.attrs, **attrs})
            if token.type == "image":
                if not token.content.strip():
                    raise ValueError("ajouter une description à l’image")
                src = image(root, token.attrGet("src"))
                return replace(token, attrs={**token.attrs, "src": src})
            return token
        except (ValueError, OSError) as error:
            raise ValueError(f"{filename}:{line} · {error}") from error

    parts = [adapt(t, t.map[0] + 1 if t.map else 1) for t in tokens]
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
        if not title.content or any(t.type != "text" for t in title.children):
            raise ValueError(f"{name}:{line} · titre attendu en texte simple")
        yield heading.tag, title.content, line, tokens[start + 3:end]


def split_slide(tokens, where):
    breaks = [i for i, t in enumerate(tokens) if t.type == "hr" and t.level == 0]
    if len(breaks) != 1 or breaks[0] in (0, len(tokens) - 1):
        raise ValueError(f"{where} · séparer diapo et support par une ligne --- "
                         "entourée de lignes vides, avec du texte de chaque côté")
    index = breaks[0]
    return tokens[:index], tokens[index + 1:]


def markdown_parser():
    return MarkdownIt("commonmark", {"html": False}).enable(["table", "strikethrough"])


def markdown(root, code, private, text=None):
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
        match = re.fullmatch(r"(.+?)\s+\{#(" + ID + r")\}", label)
        if tag != "h3" or not match:
            raise ValueError(f"{where} · écrire « ### Titre {{#id}} » après le titre du chapitre")
        heading, key = match.groups()
        if key in entries:
            raise ValueError(f"{where} · identifiant répété « {key} »")
        body, support = split_slide(tokens, where)
        entries[key] = (chapter, pending, heading, line, body, support)
        pending = False
    if not entries or pending:
        raise ValueError(f"{name}:{line} · diapo manquante")

    def render(part, file=name):
        return render_part(parser, part, root, file, code, entries)

    slides = tuple(Slide(key, group, start, heading, row, detail[0].map[0] + 1,
                         render(short), render(detail))
                   for key, (group, start, heading, row, short, detail) in entries.items())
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


def edition(root, code, options, interfaces, private):
    where = f"cours.toml · langues.{code}"
    if not isinstance(options, dict) or set(options) - {"nom", "sens", "interface"}:
        raise ValueError(f"{where} accepte nom, sens et interface")
    name = options.get("nom", code)
    direction = options.get("sens", "ltr")
    ui = options.get("interface", code.split("-")[0].lower())
    if not isinstance(name, str) or not name.strip() or direction not in ("ltr", "rtl"):
        raise ValueError(f"{where} · nom non vide et sens ltr ou rtl attendus")
    if not isinstance(ui, str) or ("interface" in options and ui not in interfaces):
        raise ValueError(f"{where} · choisir une interface parmi {', '.join(interfaces)}")
    return Edition(code, name, direction, interfaces.get(ui, interfaces["fr"]),
                   *markdown(root, code, private))


def load(root, *, private=False):
    try:
        config = tomllib.loads(read(root, "cours.toml"))
    except tomllib.TOMLDecodeError as error:
        raise ValueError(f"cours.toml · {error}") from error
    options = config.get("langues")
    if not isinstance(options, dict) or not options or set(config) != {"langues"}:
        raise ValueError("cours.toml · prévoir au moins une section [langues.fr] ou équivalente")
    try:
        validate_languages(options)
    except ValueError as error:
        raise ValueError(f"cours.toml · {error}") from error
    interfaces = tomllib.loads((WEB / "interface.toml").read_text(encoding="utf8"))
    editions = tuple(edition(root.resolve(), code, opts, interfaces, private)
                     for code, opts in options.items())
    first = editions[0]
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


def page(editions, *, revision="", projection="", sharing=False, screen=False, editable=False):
    def asset(name):
        return (WEB / name).read_text(encoding="utf8")

    template = Environment(loader=FileSystemLoader(WEB), autoescape=True, undefined=StrictUndefined,
                           trim_blocks=True, lstrip_blocks=True).get_template("lecteur.html")
    # Distinguer les cours dans un onglet sans stocker d’adresse de revue.
    first = editions[0]
    key = sha256(f"{first.title}\n{first.slides[0].id}".encode()).hexdigest()[:20]
    return template.render(editions=editions, first=first, key=key, revision=revision,
                           projection=projection, sharing=sharing, screen=screen, asset=asset,
                           editable=editable and bool(projection) and not screen).encode("utf8")
