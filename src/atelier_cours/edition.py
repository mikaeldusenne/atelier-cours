"""Modifier une seule diapo et son support, identifiés dans la langue active."""

from functools import lru_cache
from hashlib import sha256
from pathlib import Path
import re
from tempfile import TemporaryDirectory

from .cours import markdown, markdown_parser, sections


def block(text, name, key):
    # Les titres dans un bloc de code ne délimitent pas une diapo.
    headings = sections(markdown_parser(), text, name, ("h1", "h2", "h3"))
    first = next(row - 1 for tag, title, row, _ in headings
                 if tag == "h3" and title.endswith("{#" + key + "}"))
    end = next((row - 1 for _, _, row, _ in headings), None)
    lines = re.split(r"(?<=\n)|(?<=\r)(?!\n)", text)
    before = "".join(lines[:first])
    content = "".join(lines[first:end]).rstrip("\r\n")
    return before, content, text[len(before) + len(content):]


# Seule la découpe des fichiers sur disque est réutilisée entre deux frappes.
file_block = lru_cache(maxsize=4)(block)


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
    before, current, after = file_block(text, path.name, key)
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
    candidate = before + source + after
    _, slides, _ = markdown(root, edition.code, False, candidate)
    if plan(slides) != plan(edition.slides) or (action != "lire" and block(source, path.name, key)[1] != source):
        raise ValueError(f"{path.name} · conserver le titre ### avec {{#{key}}} et la structure du cours")
    slide = next(s for s in slides if s.id == key)
    if action == "enregistrer":
        encoding = "utf-8-sig" if original.startswith(b"\xef\xbb\xbf") else "utf-8"
        if not replace_file(path, original, candidate.encode(encoding)):
            return 409, {}
    return 200, {"titre": slide.title, "diapo": slide.body, "support": slide.support,
                 "empreinte": sha256(source.encode()).hexdigest(),
                 **({"source": source.replace("\r\n", "\n")} if action == "lire" else {})}
