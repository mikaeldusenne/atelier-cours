"""Modifier une seule diapo et son support, identifiés dans la langue active."""

from functools import lru_cache
from hashlib import sha256
from pathlib import Path
import re
from tempfile import TemporaryDirectory

from .cours import HEADING, markdown, markdown_parser, sections


@lru_cache(maxsize=4)
def boundaries(text, name):
    # Les titres dans un bloc de code ne délimitent pas une diapo.
    starts = [0, *(m.end() for m in re.finditer(r"\r\n?|\n", text))]
    headings = [(tag, title, starts[line - 1]) for tag, title, line, _ in
                sections(markdown_parser(), text, name, ("h1", "h2", "h3"))]
    return {match[2]: (start, end)
            for (tag, title, start), (_, _, end) in zip(headings, headings[1:] + [("", "", len(text))])
            if tag == "h3" and (match := HEADING.fullmatch(title))}


def block(text, name, key):
    start, end = boundaries(text, name)[key]
    content = text[start:end].rstrip("\r\n")
    return text[:start], content, text[start + len(content):]


def replace_file(path, original, content):
    with TemporaryDirectory(dir=path.parent) as folder:
        temp = Path(folder) / path.name
        temp.write_bytes(content)
        temp.chmod(path.stat().st_mode & 0o777)
        if path.is_symlink() or path.read_bytes() != original:
            return False
        temp.replace(path)
        return True


def plan(slides):
    return [(s.id, s.chapter, s.chapter_start) for s in slides]


def edit(root, edition, key, data):
    # Le chemin vient de cours.toml. Aucune adresse de fichier dans la requête.
    path = root / f"{edition.code}.md"
    if path.is_symlink() or not path.is_file():
        return 403, {}
    original = path.read_bytes()
    text = original.decode("utf-8-sig")
    if key not in boundaries(text, path.name):
        return 409, {}
    before, current, after = block(text, path.name, key)
    action = data["action"]
    digest = sha256(current.encode()).hexdigest()
    source = current if action == "lire" else data["source"]
    if action not in ("lire", "apercu", "enregistrer") or not isinstance(source, str):
        return 400, {}
    if action != "lire" and data["empreinte"] != digest:
        return 409, {}

    newline = "\r\n" if "\r\n" in current else "\n"
    if action != "lire":
        source = source.replace("\r\n", "\n").rstrip("\n").replace("\n", newline)
    if action == "enregistrer":
        candidate = before + source + after
        _, slides, _ = markdown(root, edition.code, False, candidate)
        if plan(slides) != plan(edition.slides) or boundaries(source, path.name).get(key) != (0, len(source)):
            raise ValueError(f"{path.name} · conserver le titre ### avec {{#{key}}} et la structure du cours")
        slide = next(s for s in slides if s.id == key)
        encoding = "utf-8-sig" if original.startswith(b"\xef\xbb\xbf") else "utf-8"
        if not replace_file(path, original, candidate.encode(encoding)):
            return 409, {}
    else:
        # Éviter de rendre tout le cours à chaque frappe. L'enregistrement valide le fichier complet.
        ids = tuple(s.id for s in edition.slides)
        _, slides, _ = markdown(root, edition.code, False, "# Aperçu\n\n" + source, outline=ids)
        if plan(slides) != [(key, "", False)]:
            raise ValueError(f"{path.name} · conserver une seule diapo avec {{#{key}}}")
        slide = slides[0]
    return 200, {"titre": slide.heading, "titre_support": slide.support_heading,
                 "styles": slide.styles,
                 "diapo": slide.body, "support": slide.support,
                 "empreinte": sha256(source.encode()).hexdigest(),
                 **({"source": source.replace("\r\n", "\n")} if action == "lire" else {})}
