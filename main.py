"""Run the local ShelfSpace browser app with python3 main.py."""
import argparse
from collections import defaultdict
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
from threading import Lock
from urllib.parse import urlsplit

from demo import make_library
from library_service import (
    BookNotFoundError, InvalidInputError, LibraryError, LibraryService,
    LoanNotFoundError, LOAN_PERIOD,
)

WEB = Path(__file__).resolve().parent / "web"
TYPES = {".html": "text/html; charset=utf-8", ".js": "text/javascript; charset=utf-8",
         ".css": "text/css; charset=utf-8", ".svg": "image/svg+xml", ".woff2": "font/woff2"}
MAX_BODY = 8192


def snapshot(library: LibraryService) -> dict:
    """One consistent view of inventory, active loans and return history."""
    today = library.today()
    overdue = {loan.loan_id for loan in library.list_overdue(today)}
    copies = defaultdict(list)
    for copy in library.books.list_copies():
        copies[copy.book.isbn].append(copy.is_available)
    books = [
        dict(title=b.title, author=b.author, isbn=b.isbn, total=len(copies[b.isbn]),
             available=sum(copies[b.isbn]))
        for b in library.books.list()
    ]
    loans = [
        dict(id=loan.loan_id, isbn=loan.copy.book.isbn, copy=loan.copy.copy_id,
             borrower=loan.borrower_name, due=loan.due_date.isoformat(),
             returned=loan.returned, overdue=loan.loan_id in overdue)
        for loan in reversed(library.loans.list())
    ]
    return dict(books=books, loans=loans, today=today.isoformat(),
                due=(today + LOAN_PERIOD).isoformat())


def change(library: LibraryService, route: str, data: dict) -> None:
    """Map the four form actions onto the same service used in the tests."""
    if route == "/api/books":
        library.add_book(data.get("title"), data.get("author"), data.get("isbn"), data.get("count"))
    elif route == "/api/copies":
        library.add_copies(data["isbn"], data.get("count"))
    elif route == "/api/checkout":
        library.checkout(data["isbn"], data.get("borrower"))
    elif route == "/api/return":
        library.return_copy(data["id"])


ROUTES = {"/api/books": "isbn", "/api/copies": "isbn", "/api/checkout": "isbn", "/api/return": "id"}


class LibraryServer(ThreadingHTTPServer):
    def __init__(self, library: LibraryService, port: int):
        self.library = library
        self.lock = Lock()
        super().__init__(("127.0.0.1", port), Handler)


class Handler(BaseHTTPRequestHandler):
    server: LibraryServer

    def send_bytes(self, status: int, data: bytes, mime: str):
        self.send_response(status)
        self.send_header("Content-Type", mime)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store" if "json" in mime else "no-cache")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Content-Security-Policy",
                         "default-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'self'")
        self.end_headers()
        self.wfile.write(data)

    def reply(self, status, payload):
        self.send_bytes(status, json.dumps(payload).encode(), "application/json")

    def local_request(self):
        port = self.server.server_port
        host = self.headers.get("Host")
        origin = self.headers.get("Origin")
        if host in {f"127.0.0.1:{port}", f"localhost:{port}"} and origin in (None, f"http://{host}"):
            return True
        self.reply(403, {"error": "Open ShelfSpace using the local address printed in Terminal."})
        return False

    def do_GET(self):
        if not self.local_request():
            return
        route = urlsplit(self.path).path
        if route == "/api/library":
            with self.server.lock:
                result = snapshot(self.server.library)
            self.reply(200, result)
            return
        file = (WEB / ("index.html" if route == "/" else route.lstrip("/"))).resolve()
        if file.is_relative_to(WEB) and file.suffix in TYPES and file.is_file():
            self.send_bytes(200, file.read_bytes(), TYPES[file.suffix])
        else:
            self.reply(404, {"error": "Page not found."})

    def do_POST(self):
        if not self.local_request():
            return
        route = self.path
        if route not in ROUTES:
            return self.reply(404, {"error": "Unknown action."})
        if self.headers.get_content_type() != "application/json":
            return self.reply(415, {"error": "Send a JSON object."})
        try:
            size = int(self.headers.get("Content-Length", "0"))
            if not 0 < size <= MAX_BODY:
                raise ValueError
            data = json.loads(self.rfile.read(size))
            if not isinstance(data, dict) or not isinstance(data.get(ROUTES[route]), str):
                raise ValueError
        except (ValueError, RecursionError):
            return self.reply(400, {"error": "Check the form fields and try again."})
        try:
            # Keep each operation and its response together across browser tabs.
            with self.server.lock:
                change(self.server.library, route, data)
                result = snapshot(self.server.library)
        except LibraryError as exc:
            status = 409
            if isinstance(exc, (BookNotFoundError, LoanNotFoundError)):
                status = 404
            elif isinstance(exc, InvalidInputError):
                status = 400
            return self.reply(status, {"error": str(exc), "type": type(exc).__name__})
        self.reply(200, result)


def main():
    parser = argparse.ArgumentParser(description="Local ShelfSpace lending desk")
    parser.add_argument("--port", type=int, default=8765)
    parser.add_argument("--empty", action="store_true", help="Start without the sample catalog")
    args = parser.parse_args()
    with LibraryServer(make_library(seed=not args.empty), args.port) as server:
        print(f"ShelfSpace → http://127.0.0.1:{server.server_port}", flush=True)
        print("Data stays in memory until you stop this server with Ctrl+C.", flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass


if __name__ == "__main__":
    main()
