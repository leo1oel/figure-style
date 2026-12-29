"""Intent: the owner marks figures up on a page of their own: its link opens on the computer they are using, only their own
devices reach it, the notes go back to the agent that drew the figures, and that agent is never stuck waiting. Three
rules follow, each checked for every case up to a bound on the real scripts/desk.py:
only the owner's devices with the page's address reach it; a note lands in its own figure's file; no Send is lost or taken twice."""

import itertools
import json
import socket
import threading
import time
from types import SimpleNamespace

import pytest

import desk

SECRET = "qThePagesOwnSecretPath"
# What `tailscale status --json` says, cut to what matters here: two devices of the owner's and one that somebody else shared.
STATUS = {
    "BackendState": "Running",
    "Self": {"DNSName": "studio.example.ts.net.", "UserID": 1111, "TailscaleIPs": ["100.80.1.1", "fd7a:115c:a1e0::1"]},
    "CurrentTailnet": {"MagicDNSEnabled": True},
    "Peer": {
        "nodekey:a": {"DNSName": "laptop.example.ts.net.", "UserID": 1111, "TailscaleIPs": ["100.80.1.2", "fd7a:115c:a1e0::2"]},
        "nodekey:b": {"DNSName": "server.friend.ts.net.", "UserID": 2222, "ShareeNode": True, "TailscaleIPs": ["100.80.1.3", "fd7a:115c:a1e0::3"]},
        "nodekey:c": {"DNSName": "just-added.example.ts.net.", "UserID": 1111, "TailscaleIPs": None},
    },
}
OWN = ["100.80.1.1", "fd7a:115c:a1e0::1", "100.80.1.2", "fd7a:115c:a1e0::2"]
OTHERS = ["100.80.1.3", "fd7a:115c:a1e0::3", "100.80.1.9", "192.168.1.20", "10.0.0.5", "203.0.113.7", "0.0.0.0", "::1", ""]


@pytest.fixture
def batch(tmp_path, monkeypatch):
    """The page of a few figures as desk.py keeps it, without its process: its folder and a server's view of it."""
    monkeypatch.setenv("XDG_CACHE_HOME", str(tmp_path / "cache"))

    def make(count, *, private=True, status=None):
        monkeypatch.setattr(desk, "tailnet", lambda: status)
        figures = [tmp_path / f"figure-{i}" for i in range(count)]
        folder = desk.room(figures)
        folder.mkdir(parents=True)
        for figure in figures:
            figure.mkdir()
        (folder / "page.html").write_text("<!doctype html><title>the figures</title>")
        (folder / "desk.json").write_text(json.dumps({"figures": [str(f) for f in figures], "secret": SECRET, "port": 0}))
        return figures, folder, desk.Desk(folder, private=private)

    return make


def ask(server, address, method, path, body=b""):
    """One request from a device, through the real handler: what it answers, as (status, body)."""
    ours, theirs = socket.socketpair()
    with ours, theirs:
        ours.sendall(f"{method} {path} HTTP/1.1\r\nHost: x\r\nContent-Length: {len(body)}\r\n\r\n".encode() + body)
        ours.shutdown(socket.SHUT_WR)
        desk.Handler(theirs, (address, 50000), SimpleNamespace(desk=server))
        theirs.close()
        head, _, answer = b"".join(iter(lambda: ours.recv(65536), b"")).partition(b"\r\n\r\n")
    return int(head.split()[1]), answer


def files(folder, figures):
    return {str(f): f.read_bytes() for root in (folder, *figures) for f in root.iterdir() if f.is_file()}


@pytest.mark.parametrize("private", [False, True])
def test_only_the_owners_devices_with_the_secret_address_read_or_write(batch, private):
    """Rule: only the computer that serves the page and the owner's own devices, and only at the page's secret address, can see the
    figures or change anything. Every device, secret, page and method below."""
    figures, folder, server = batch(2, private=private, status=STATUS)
    body = json.dumps({"figure": "figure-0", "notes": [{"n": 1, "say": "换个颜色"}]}).encode()
    good = {("GET", ""), ("GET", "notes"), ("POST", "0/save"), ("POST", "1/save"), ("POST", "send")}
    secrets = [SECRET, "", SECRET[:-1], SECRET + "A", SECRET.lower(), "notes", "%71" + SECRET[1:], "é"]
    whats = ["", "notes", "0/save", "1/save", "send", "2/save", "-1/save", "save", "desk.json", "../desk.json", "..%2fdesk.json"]
    right = {"127.0.0.1", *([] if private else OWN)}
    cases = let_in = 0
    for address, secret, what, method in itertools.product(["127.0.0.1", *OWN, *OTHERS], secrets, whats, ["GET", "POST"]):
        for path in {f"/{secret}/{what}", f"/{secret}", f"/x/{secret}/{what}"}:
            before = files(folder, figures)
            status, answer = ask(server, address, method, path.encode().decode("latin-1"), body)
            allowed = address in right and secret == SECRET and path == f"/{secret}/{what}" and (method, what) in good
            cases, let_in = cases + 1, let_in + allowed
            if allowed:
                assert status in (200, 204), (address, method, path)
            else:
                assert (status, answer) == (404, b""), (address, method, path)
                assert files(folder, figures) == before, (address, method, path)
    assert (cases, let_in) == (2 * 14 * 8 * 11 * 3, len(right) * len(good))


def test_each_figures_notes_land_in_its_own_file_and_read_back(batch):
    """Rule: what is saved for a figure is in that figure's notes.json and in no other, and the page reads back exactly that.
    Every order of up to 3 saves over a page of 3 figures, with 3 different lists."""
    figures, _, server = batch(3)
    lists = [[], [{"n": 1, "mark": "circle", "say": "把这段标出来 </script> \"引号\" \\ 🙂", "at": [[0.1, 0.25]]}],
             [{"n": 2, "mark": "arrow", "say": "", "on": [{"key": "table:r1c3", "value": "1.6%"}]}, {"n": 4, "mark": "point", "say": "\u2028\n", "on": []}]]
    orders = 0
    for order in itertools.product(itertools.product(range(3), range(3)), repeat=3):
        orders += 1
        want = [None, None, None]
        for figure in figures:
            (figure / "notes.json").unlink(missing_ok=True)
        for place, which in order:
            want[place] = {"figure": figures[place].name, "layout": "wide", "next": 5, "notes": lists[which]}
            assert ask(server, "127.0.0.1", "POST", f"/{SECRET}/{place}/save", json.dumps(want[place]).encode())[0] == 204
            on_disk = [json.loads(f.read_text()) if (f := figure / "notes.json").is_file() else None for figure in figures]
            assert on_disk == want, order
            assert json.loads(ask(server, "127.0.0.1", "GET", f"/{SECRET}/notes")[1])["saved"] == want, order
    assert orders == 9**3


def test_no_send_is_lost_or_taken_twice_whatever_comes_between(batch):
    """Rule: after the owner presses Send, the next wait returns at once, however late it starts, and no other wait returns for it.
    Every order of up to 7 of: Send, a wait that takes what is there, a wait with nobody, the server starting again."""
    figures, folder, server = batch(1)
    orders = 0
    for order in itertools.product(["send", "wait", "restart"], repeat=7):
        orders += 1
        (folder / "sent").unlink(missing_ok=True)
        pending = False
        for step in order:
            if step == "send":
                assert ask(server, "127.0.0.1", "POST", f"/{SECRET}/send") == (200, b"false"), order
                pending = True
            elif step == "wait":
                assert desk.wait(figures, 0) is pending, order
                pending = False
            else:
                server = desk.Desk(folder, private=True)
    assert orders == 3**7


@pytest.mark.parametrize("waits", [1, 2, 3])
def test_of_several_waits_one_takes_the_send_and_the_owner_is_told_so(batch, monkeypatch, waits):
    """The same rule while waits stand side by side, as when an agent starts a new one and the old one still runs. All look at
    the same moments, and macOS lets two that delete one file at once both succeed."""
    figures, _, server = batch(1)
    looking, took, take = set(), [], desk.take
    monkeypatch.setattr(desk, "take", lambda folder: looking.add(threading.get_ident()) or take(folder))
    threads = [threading.Thread(target=lambda: took.append(desk.wait(figures, 1.5))) for _ in range(waits)]
    for t in threads:
        t.start()
    while len(looking) < waits:
        time.sleep(0.01)
    assert ask(server, "127.0.0.1", "POST", f"/{SECRET}/send") == (200, b"true")
    # One that ends, whether it took the Send or gave up, does not make the page think that nobody waits any more.
    assert server.awaited() is (waits > 1)
    for t in threads:
        t.join()
    assert sorted(took) == [False] * (waits - 1) + [True]
