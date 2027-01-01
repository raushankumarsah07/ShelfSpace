import json
from concurrent.futures import ThreadPoolExecutor
from http.client import HTTPConnection
from threading import Thread

import pytest

from demo import make_library
from main import LibraryServer, snapshot

BOOK = dict(title="Little Women", author="Louisa May Alcott", isbn="9780147514011", count=1)
CHECKOUT = dict(isbn=BOOK["isbn"], borrower="Raushan")


@pytest.fixture
def request_json():
    with LibraryServer(make_library(seed=False), 0) as server:
        worker = Thread(target=server.serve_forever, args=(0.02,), daemon=True)
        worker.start()

        def request(path, payload=None, headers=None):
            conn = HTTPConnection("127.0.0.1", server.server_port, timeout=5)
            try:
                conn.request("GET" if payload is None else "POST", path, json.dumps(payload),
                             {"Content-Type": "application/json", **(headers or {})})
                response = conn.getresponse()
                return response.status, json.loads(response.read())
            finally:
                conn.close()

        yield request
        server.shutdown()
        worker.join()


def test_demo_includes_all_loan_states():
    data = snapshot(make_library())
    assert any(l["overdue"] for l in data["loans"])
    assert any(l["returned"] for l in data["loans"])
    assert any(b["available"] == 0 for b in data["books"])
    assert sum(b["total"] - b["available"] for b in data["books"]) == sum(
        not l["returned"] for l in data["loans"])


def test_full_lending_flow(request_json):
    assert request_json("/api/library")[1]["books"] == []
    assert request_json("/api/books", BOOK)[0] == 200
    assert request_json("/api/books", BOOK)[0] == 409
    status, state = request_json("/api/checkout", CHECKOUT)
    assert status == 200 and state["books"][0]["available"] == 0
    loan = state["loans"][0]
    assert loan["due"] == state["due"]
    assert request_json("/api/checkout", CHECKOUT)[1]["type"] == "NoCopyAvailableError"
    assert request_json("/api/return", {"id": "bad"})[0] == 404
    state = request_json("/api/return", {"id": loan["id"]})[1]
    assert state["books"][0]["available"] == 1 and state["loans"][0]["returned"]
    assert request_json("/api/return", {"id": loan["id"]})[1]["type"] == "AlreadyReturnedError"
    assert request_json("/api/copies", BOOK)[1]["books"][0]["available"] == 2


def test_simultaneous_requests_for_the_last_copy(request_json):
    request_json("/api/books", BOOK)
    with ThreadPoolExecutor(2) as pool:
        results = list(pool.map(lambda _: request_json("/api/checkout", CHECKOUT)[0], range(2)))
    assert sorted(results) == [200, 409]
    assert len(request_json("/api/library")[1]["loans"]) == 1


def test_rejects_invalid_input(request_json):
    for bad in [[], {}, {"isbn": []}, {**BOOK, "count": 0}]:
        assert request_json("/api/books", bad)[0] == 400
    assert request_json("/api/books", BOOK, {"Origin": "https://example.com"})[0] == 403
    assert request_json("/api/books", BOOK, {"Content-Type": "text/plain"})[0] == 415
    assert request_json("/../main.py")[0] == 404
    assert request_json("/api/library")[1]["books"] == []
