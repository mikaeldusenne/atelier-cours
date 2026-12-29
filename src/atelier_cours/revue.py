"""Revue en mémoire. Seule la commande locale peut relire le repère."""

import hashlib
import html
import ipaddress
import json
import os
import secrets
import socket
import socketserver
import stat
import tempfile
import threading
import time
from contextlib import contextmanager
from dataclasses import dataclass, replace
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from .cours import load, page
from .edition import edit

TTL = 15 * 60
LOCAL = hasattr(socketserver, "UnixStreamServer") and hasattr(os, "getuid")
ZONES = {
    "diapo": ("diapo", "notes"),
    "lecture": ("diapo", "notes"),
    "presentation": ("diapo",),
    "support": ("support", "notes"),
    "duo": ("diapo", "support", "notes"),
    "plan": ("plan",),
    "edition": ("diapo", "support", "markdown"),
}


def signature(root):
    paths = [root / "cours.toml", *root.glob("*.md"), *(root / "notes").glob("*.md")]
    media = root / "medias"
    if not media.is_symlink():
        paths.extend(media.rglob("*"))

    def stamp(path):
        try:
            info = path.stat()
            return info.st_mtime_ns, info.st_size, info.st_ino
        except OSError:
            return None

    return tuple((path, stamp(path)) for path in sorted(paths))


@dataclass(frozen=True)
class Snapshot:
    revision: str = ""
    time: int = 0
    editions: tuple = ()
    content: bytes = b""


def render(previous, editions, **options):
    if editions == previous.editions:
        return previous
    revision = secrets.token_hex(8)
    content = page(editions, revision=revision, **options)
    return Snapshot(revision, int(time.time()), editions, content)


def slides_only(edition):
    # Une retouche du support ou des notes ne doit pas recharger la projection.
    slides = tuple(replace(slide, support="", support_heading="", line=0, support_line=0) for slide in edition.slides)
    return replace(edition, slides=slides, notes={})


def reference(editions, data):
    edition = next(ed for ed in editions if ed.code == data["langue"])
    index, slide = next((i, s) for i, s in enumerate(edition.slides) if s.id == data["id"])
    pane = data["volet"]
    if pane not in ZONES:
        raise ValueError
    selection = data.get("selection")
    zone = pane
    if selection is not None:
        zone = selection["zone"]
        text = selection["texte"]
        if zone not in ZONES[pane] or not isinstance(text, str) or not text.strip():
            raise ValueError
        selection = {"zone": zone, "texte": text[:2000],
                     "tronquee": len(text) > 2000 or selection.get("tronquee") is True}
    file = f"{edition.code}.md"
    line = slide.support_line if zone == "support" else slide.line
    if zone == "notes":
        file = f"notes/{file}"
        line = edition.notes[slide.id]["line"]
    return {"langue": edition.code, "diapo": index + edition.first_number, "id": slide.id, "volet": pane,
            "source": file, "ligne": line, "selection": selection,
            **({"brouillon": data.get("brouillon") is True} if pane == "edition" else {})}


class Review:
    def __init__(self, root, *, editable=False):
        self.root = root
        self.editable = editable
        self.write_lock = threading.Lock()
        self.lock = threading.Lock()
        self.stamp = None
        self.projection = "/" + secrets.token_urlsafe(24) + "/"
        self.last = Snapshot()
        self.projected = Snapshot()
        self.error = ""
        self.clear()
        self.scan()

    def clear(self):
        self.owner = ""
        self.ref = None
        self.received = 0

    def scan(self):
        stamp = signature(self.root)
        with self.lock:
            if self.owner and time.monotonic() - self.received >= TTL:
                self.clear()
        if self.stamp == stamp:
            return
        self.stamp = stamp
        try:
            editions = load(self.root, private=True)
            public = tuple(map(slides_only, editions))
            projected = render(self.projected, public, screen=True)
            private = render(self.last, editions, projection=self.projection, sharing=LOCAL, editable=self.editable)
        except (OSError, ValueError) as error:
            with self.lock:
                self.error = str(error)
            return
        with self.lock:
            if private is not self.last:
                self.ref = None
            self.last, self.projected = private, projected
            self.error = ""

    def content(self):
        with self.lock:
            return self.last.content or (
                '<!doctype html><meta charset="utf-8"><meta http-equiv="refresh" content="2">'
                '<title>Revue privée</title><h1>En attente d’une correction</h1><p>'
                + html.escape(self.error) + "</p>").encode("utf8")

    def status(self, selection=False):
        with self.lock:
            result = {"version": self.last.revision, "rendu": self.last.time, "erreur": self.error}
            if selection:
                result["repere"] = ({**self.ref, "age_secondes": int(time.monotonic() - self.received)}
                                    if self.ref else None)
            return result

    def edit(self, data):
        with self.write_lock:
            try:
                edition = next(ed for ed in self.last.editions if ed.code == data["langue"])
                key = next(s.id for s in edition.slides if s.id == data["id"])
                return edit(self.root, edition, key, data)
            except StopIteration:
                return 409, {}
            except ValueError as error:
                return 422, {"erreur": str(error)}
            except OSError:
                return 503, {}

    def update(self, data):
        with self.lock:
            action = data["action"]
            if action != "activer" and (not self.owner or data["session"] != self.owner):
                return 403, {}
            if action == "arreter":
                self.clear()
                return 200, {}
            if action not in ("activer", "suivre"):
                raise ValueError
            if data["version"] != self.last.revision:
                return 409, {}
            self.ref = reference(self.last.editions, data)
            self.received = time.monotonic()
            if action == "activer":
                self.owner = secrets.token_urlsafe(18)
            return 200, {"session": self.owner}


def endpoint(root):
    if not LOCAL:
        raise ValueError("Le repère local nécessite des sockets Unix.")
    folder = Path(tempfile.gettempdir()) / f"atelier-cours-{os.getuid()}"
    folder.mkdir(mode=0o700, exist_ok=True)
    info = folder.lstat()
    if not stat.S_ISDIR(info.st_mode) or info.st_uid != os.getuid() or info.st_mode & 0o077:
        raise ValueError("Répertoire temporaire du repère non privé")
    key = hashlib.sha256(os.fsencode(root.resolve())).hexdigest()[:20]
    return str(folder / f"{key}.sock")


def repere(root, selection):
    path = endpoint(root)
    if not Path(path).is_socket():
        raise ValueError("Aucune revue active pour ce dossier et ce compte")
    with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as client:
        try:
            client.settimeout(3)
            client.connect(path)
            client.sendall(b"+" if selection else b"-")
            with client.makefile("rb") as stream:
                return json.load(stream)
        except (ConnectionError, FileNotFoundError, TimeoutError) as error:
            raise ValueError("Aucune revue joignable pour ce dossier et ce compte") from error


@contextmanager
def local_reader(review):
    if not LOCAL:
        yield
        return
    path = endpoint(review.root)
    if Path(path).is_socket():
        try:
            repere(review.root, False)
        except ValueError as error:
            if not isinstance(error.__cause__, ConnectionRefusedError):
                raise
            Path(path).unlink(missing_ok=True)
        else:
            raise ValueError("Une revue est déjà active pour ce dossier")

    class Read(socketserver.BaseRequestHandler):
        def handle(self):
            self.request.settimeout(2)
            result = review.status(selection=self.request.recv(1) == b"+")
            self.request.sendall(json.dumps(result).encode())

    with socketserver.UnixStreamServer(path, Read) as local:
        threading.Thread(target=local.serve_forever, daemon=True).start()
        try:
            yield
        finally:
            local.shutdown()
            Path(path).unlink(missing_ok=True)


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass  # Le chemin et les en-têtes restent privés.

    def setup(self):
        super().setup()
        self.connection.settimeout(6)

    def send(self, code, payload=b""):
        binary = isinstance(payload, bytes)
        body = payload if binary else json.dumps(payload).encode()
        self.send_response(code)
        self.send_header("Content-Type", ("text/html" if binary else "application/json") + "; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("X-Frame-Options", "DENY")
        self.send_header("Cross-Origin-Resource-Policy", "same-origin")
        self.end_headers()
        self.wfile.write(body)

    def route(self, resource, *, projection=False):
        prefix = self.server.review.projection if projection else self.server.prefix
        return (self.headers.get("Host") == self.server.host
                and self.path == prefix + resource)

    def do_GET(self):
        review = self.server.review
        if self.route(""):
            self.send(200, review.content())
        elif self.route("etat"):
            self.send(200, review.status())
        elif self.route("", projection=True):
            self.send(200, review.projected.content)
        elif self.route("etat", projection=True):
            self.send(200, {"version": review.projected.revision})
        else:
            self.send(404)

    def do_POST(self):
        review = self.server.review
        editing = review.editable and self.route("edition")
        if not editing and not (LOCAL and self.route("repere")):
            return self.send(404)
        if (self.headers.get("Origin") != f"http://{self.server.host}"
                or self.headers.get_content_type() != "application/json"):
            return self.send(403)
        try:
            size = int(self.headers.get("Content-Length", "0"))
            if not 0 < size <= (256 * 1024 if editing else 16384):
                return self.send(413, {"erreur": "La requête dépasse 256 Kio."} if editing else {})
            data = json.loads(self.rfile.read(size))
            if not isinstance(data, dict):
                return self.send(400)
            self.send(*(review.edit(data) if editing else review.update(data)))
        except (ValueError, KeyError, TypeError, StopIteration, RecursionError, AttributeError):
            self.send(400)


def interface(lan):
    if not lan:
        return ipaddress.IPv4Interface("127.0.0.1/32")
    value = ipaddress.IPv4Interface(lan)
    private = ("10.0.0.0/8", "172.16.0.0/12", "192.168.0.0/16")
    if (not any(value.network.subnet_of(ipaddress.IPv4Network(subnet)) for subnet in private)
            or value.ip in (value.network.network_address, value.network.broadcast_address)):
        raise ValueError("--lan exige l’adresse IPv4 privée de ce poste et son préfixe, ex. 192.168.1.23/24")
    return value


class Server(ThreadingHTTPServer):
    def __init__(self, review, address, port):
        self.review = review
        self.network = address.network
        self.prefix = "/" + secrets.token_urlsafe(24) + "/"
        super().__init__((str(address.ip), port), Handler)
        self.host = f"{address.ip}:{self.server_port}"

    def verify_request(self, request, client_address):
        return ipaddress.IPv4Address(client_address[0]) in self.network

    def service_actions(self):
        self.review.scan()


def serve(root, lan, port, *, editable=False):
    if not 0 <= port <= 65535:
        raise ValueError("Port attendu de 0 à 65535")
    address = interface(lan)
    review = Review(root, editable=editable)
    with local_reader(review), Server(review, address, port) as server:
        if lan:
            print("LAN · HTTP sans chiffrement, réseau de confiance uniquement.")
        if editable:
            print("Édition activée · toute personne disposant du lien de revue peut modifier le Markdown.")
        print(f"Revue privée avec notes · Ctrl+C pour arrêter\nhttp://{server.host}{server.prefix}", flush=True)
        server.serve_forever(poll_interval=0.5)
