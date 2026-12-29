"""The server behind the page the owner marks figures up on. It outlives the command that started it, so nobody waits for the owner.

Everything about one batch of figures lives in one private folder of the user's cache: page.html, what desk.json says of the
server, and `sent`, there from the owner's Send until a `--wait` takes it. The page and its address therefore outlast the server.
"""

import contextlib
import fcntl
import hashlib
import http.client
import http.server
import json
import os
import plistlib
import re
import secrets
import shutil
import signal
import socket
import socketserver
import subprocess
import sys
import threading
import time
from pathlib import Path

from build import FigureError

# How long the page stays up after its last use.
A_DAY = 24 * 3600
TAILSCALE = ("tailscale", "/Applications/Tailscale.app/Contents/MacOS/Tailscale")


def room(folders: list[Path]) -> Path:
    """The private folder of these figures, the same for the same figures."""
    cache = Path(os.environ.get("XDG_CACHE_HOME") or Path.home() / ".cache") / "figure-style" / "notes"
    return cache / hashlib.sha256("\n".join(map(str, folders)).encode()).hexdigest()[:16]


def put(file: Path, text: str) -> None:
    """Replaced whole, so a reader never sees half a file."""
    part = file.with_name(file.name + ".part")
    part.write_text(text)
    os.replace(part, file)


def tailnet() -> dict | None:
    """What Tailscale says of the owner's private network, or None where it is not running."""
    for program in TAILSCALE:
        with contextlib.suppress(OSError, ValueError, subprocess.TimeoutExpired):
            # Without this the program inside the macOS app, run by a background job, starts as the app and not as its command.
            env = {**os.environ, "TAILSCALE_BE_CLI": "1"}
            status = json.loads(subprocess.run([program, "status", "--json"], capture_output=True, text=True, timeout=5, check=False, env=env).stdout)
            if status.get("BackendState") == "Running":
                return status
    return None


def owners(status: dict) -> set[str]:
    """The addresses of the owner's own devices. A device another person shared into the network has another user."""
    me = status["Self"]["UserID"]
    return {ip for device in [status["Self"], *(status.get("Peer") or {}).values()] if device.get("UserID") == me for ip in device.get("TailscaleIPs") or []}


def someone_here() -> bool:
    """Whether a page opened on this computer's screen would be seen: it was touched in the last five minutes."""
    if sys.platform == "darwin":
        told = subprocess.run(["ioreg", "-c", "IOHIDSystem", "-d", "4"], capture_output=True, text=True, check=False).stdout
        idle = re.search(r'"HIDIdleTime" = (\d+)', told)
        return bool(idle) and int(idle[1]) < 300e9
    return bool(os.environ.get("DISPLAY") or os.environ.get("WAYLAND_DISPLAY")) and "SSH_CONNECTION" not in os.environ


class Desk:
    """One batch of figures as its server sees it."""

    def __init__(self, folder: Path, *, private: bool):
        self.folder, self.private = folder, private
        told = json.loads((folder / "desk.json").read_text())
        self.secret, self.port, self.figures = told["secret"], told["port"], [Path(f) for f in told["figures"]]
        self.writing, self.used, self.asked = threading.Lock(), time.monotonic(), 0.0
        self.host, self.here, self.own = None, [], set()
        self.look_up()

    def look_up(self) -> None:
        status = None if self.private else tailnet()
        self.asked = time.monotonic()
        self.own = owners(status) if status else set()
        if status:
            self.here = status["Self"]["TailscaleIPs"]
            named = (status.get("CurrentTailnet") or {}).get("MagicDNSEnabled")
            self.host = status["Self"]["DNSName"].rstrip(".") if named else self.here[0]

    def lets_in(self, address: str) -> bool:
        """This computer and the owner's other devices, and nobody else."""
        if address == "127.0.0.1" or address in self.own:
            return True
        # A device may have joined since; asking again at most every ten seconds keeps a stranger from making work.
        if time.monotonic() - self.asked > 10:
            self.look_up()
        return address in self.own

    def saved(self) -> list[dict | None]:
        return [json.loads(f.read_text()) if (f := figure / "notes.json").is_file() else None for figure in self.figures]

    def awaited(self) -> bool:
        """Whether any `--wait` is waiting. Each holds a shared lock, which the system lets go of when its process dies."""
        with (self.folder / "waiting").open("w") as line:
            try:
                fcntl.flock(line, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except BlockingIOError:
                return True
        return False

    def send(self) -> bool:
        """Leaves the owner's Send for a `--wait` to take, and says whether one took it now."""
        sent, until = self.folder / "sent", time.monotonic() + 5
        sent.touch()
        while sent.exists() and self.awaited() and time.monotonic() < until:
            time.sleep(0.05)
        return not sent.exists()


class Server(http.server.ThreadingHTTPServer):
    """Threaded, because a browser may hold a spare connection open and say nothing on it."""

    def __init__(self, ip: str, port: int, desk: Desk):
        self.address_family, self.desk = socket.AF_INET6 if ":" in ip else socket.AF_INET, desk
        super().__init__((ip, port), Handler)

    def server_bind(self) -> None:
        # HTTPServer's own also asks for the name of the address, for a server_name nothing here reads. Where that reverse lookup
        # goes unanswered it holds the start for half a minute.
        socketserver.TCPServer.server_bind(self)
        self.server_port = self.server_address[1]


class Handler(http.server.BaseHTTPRequestHandler):
    timeout = 30

    @property
    def desk(self) -> Desk:
        return self.server.desk

    def reply(self, status: int, body: bytes = b"", kind: str = "application/json") -> None:
        self.send_response(status)
        self.send_header("Content-Type", f"{kind}; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def asked_for(self) -> str | None:
        """What is asked for under the secret address, which keeps other pages and other users of this computer out; None is refused."""
        secret, slash, what = self.path.removeprefix("/").partition("/")
        if not self.desk.lets_in(self.client_address[0]) or not slash or not secrets.compare_digest(secret.encode(), self.desk.secret.encode()):
            return None
        self.desk.used = time.monotonic()
        return what

    def do_GET(self) -> None:
        what, page = self.asked_for(), self.desk.folder / "page.html"
        if what == "":
            return self.reply(200, page.read_bytes(), "text/html")
        if what == "notes":
            return self.reply(200, json.dumps({"version": hashlib.sha256(page.read_bytes()).hexdigest(), "saved": self.desk.saved()}).encode())
        self.reply(404)

    def do_POST(self) -> None:
        what, desk = self.asked_for(), self.desk
        if what == "send":
            return self.reply(200, json.dumps(desk.send()).encode())
        figure = next((f for i, f in enumerate(desk.figures) if what == f"{i}/save"), None)
        if not figure:
            return self.reply(404)
        try:
            notes = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            assert isinstance(notes["notes"], list)
        except (ValueError, KeyError, TypeError, AssertionError):
            return self.reply(400)
        with desk.writing:
            put(figure / "notes.json", json.dumps(notes, ensure_ascii=False, indent=2) + "\n")
        self.reply(204)

    def log_message(self, *args) -> None:
        pass


def serve(folder: Path, private: bool) -> None:
    """Serves until nobody has used the page for a day, or its folder is gone."""
    desk = Desk(folder, private=private)
    try:
        servers = [Server("127.0.0.1", desk.port, desk)]
    except OSError:
        servers = [Server("127.0.0.1", 0, desk)]
    desk.port = servers[0].server_port
    # The private network's own addresses, never the one that anything on the same Wi-Fi can reach.
    for ip in desk.here:
        with contextlib.suppress(OSError):
            servers.append(Server(ip, desk.port, desk))
    if len(servers) == 1:
        desk.host = None
    for server in servers:
        threading.Thread(target=server.serve_forever, daemon=True).start()
    told = folder / "desk.json"
    put(told, json.dumps({**json.loads(told.read_text()), "port": desk.port, "host": desk.host, "private": private, "pid": os.getpid()}))
    print("ready", flush=True)
    while time.monotonic() - desk.used < A_DAY and told.exists():
        time.sleep(2)


def answers(told: dict) -> bool:
    """Whether the server desk.json names is up. Its secret proves that whatever answers there is that server."""
    if "pid" not in told:
        return False
    # Asked without urllib, which would send this through the system's proxy.
    line = http.client.HTTPConnection("127.0.0.1", told["port"], timeout=3)
    try:
        line.request("GET", f"/{told['secret']}/notes")
        return line.getresponse().status == 200
    except OSError:
        return False
    finally:
        line.close()


def dismiss(job: str) -> None:
    """Takes a job away from the system's service manager, whether or not its server still runs."""
    if sys.platform != "darwin":
        subprocess.run(["systemctl", "--user", "stop", job], capture_output=True, check=False)
        return
    name, until = f"gui/{os.getuid()}/{job}", time.monotonic() + 5
    subprocess.run(["launchctl", "bootout", name], capture_output=True, check=False)
    # launchd may answer before the job is gone, and refuses the same name again until it is.
    while not subprocess.run(["launchctl", "print", name], capture_output=True, check=False).returncode and time.monotonic() < until:
        time.sleep(0.05)


def hire(folder: Path, job: str, command: list[str]) -> None:
    """Has the system's service manager run the server, so that nothing which clears up after the caller ends it."""
    if sys.platform == "darwin":
        # Kept out of LaunchAgents, so a restart does not bring back a page whose day is over.
        plist = folder / "job.plist"
        plist.write_bytes(plistlib.dumps({"Label": job, "ProgramArguments": command, "RunAtLoad": True, "StandardErrorPath": str(folder / "server.log"),
                                          "EnvironmentVariables": {"PATH": os.environ.get("PATH", os.defpath)}}))
        asked = ["launchctl", "bootstrap", f"gui/{os.getuid()}", str(plist)]
    else:
        asked = ["systemd-run", "--user", "--collect", f"--unit={job}", f"--setenv=PATH={os.environ.get('PATH', os.defpath)}", *command]
    done = subprocess.run(asked, capture_output=True, text=True, check=False)
    until = time.monotonic() + 15
    while not done.returncode and time.monotonic() < until:
        if answers(told_of(folder)):
            return
        time.sleep(0.05)
    log = folder / "server.log"
    said = done.stderr.strip() or (log.read_text().strip() if log.is_file() else "")
    dismiss(job)
    raise FigureError(f"the page's server did not start as a background job: {said.splitlines()[-1:]}")


def halt(told: dict) -> None:
    if "job" in told:
        dismiss(told["job"])
    else:
        os.kill(told["pid"], signal.SIGTERM)
    until = time.monotonic() + 5
    while answers(told) and time.monotonic() < until:
        time.sleep(0.05)


@contextlib.contextmanager
def alone(folder: Path):
    """One command at a time, for all pages, as an agent may run `notes` and `notes --wait` side by side."""
    folder.parent.mkdir(parents=True, exist_ok=True)
    with (folder.parent / "lock").open("w") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        yield


def told_of(folder: Path) -> dict:
    file = folder / "desk.json"
    return json.loads(file.read_text()) if file.is_file() else {}


def open_desk(figures: list[Path], page: str, *, private: bool, stay: bool = False) -> tuple[dict, bool]:
    """Puts the page up, at the address it had before if it had one, and says whether the owner has yet to see it."""
    folder = room(figures)
    with alone(folder):
        # The secret in it lets its reader write notes.
        folder.mkdir(mode=0o700, exist_ok=True)
        told, file = told_of(folder), folder / "page.html"
        new = not file.is_file() or file.read_text() != page
        if new:
            put(file, page)
        up = answers(told)
        # A page once asked to stay goes on staying, so a later round need not ask again.
        stay = stay or "job" in told
        if up and told["private"] == private and (private or told["host"] or not tailnet()) and ("job" in told) == stay:
            return told, new
        if up or "job" in told:
            halt(told)
        job = f"figure-style.notes.{folder.name}"
        put(folder / "desk.json", json.dumps({"figures": [str(f) for f in figures], "secret": told.get("secret") or secrets.token_urlsafe(16), "port": told.get("port", 0),
                                              **({"job": job} if stay else {})}))
        command = [sys.executable, "-B", str(Path(__file__).resolve()), str(folder), *["private"] * private]
        if stay:
            # The interpreter itself, not the environment uv made for this run, which may lie in a cache that goes with the caller.
            hire(folder, job, [os.path.realpath(sys.executable), *command[1:]])
        else:
            with (folder / "server.log").open("w") as log:
                child = subprocess.Popen(command, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=log, text=True, start_new_session=True)
            if child.stdout.readline() != "ready\n":
                raise FigureError(f"the page's server did not start: {(folder / 'server.log').read_text().strip().splitlines()[-1:]}")
        return told_of(folder), True


def close_desk(figures: list[Path]) -> bool:
    """Takes the page down for good. The notes stay in the figures' folders."""
    folder = room(figures)
    with alone(folder):
        told = told_of(folder)
        up = answers(told)
        if up or "job" in told:
            halt(told)
        shutil.rmtree(folder, ignore_errors=True)
    return up


def take(folder: Path) -> bool:
    """Takes the owner's Send, if there is one."""
    sent = folder / "sent"
    if not sent.exists():
        return False
    # macOS tells each of two that delete one file at the same moment that it did, so only one at a time may try.
    with alone(folder):
        there = sent.exists()
        sent.unlink(missing_ok=True)
    return there


def wait(figures: list[Path], limit: float) -> bool:
    """Until the owner sends. Every Send is taken by one wait, also one from before it began; False when the time or the page is over."""
    folder, until, checked = room(figures), time.monotonic() + limit, time.monotonic()
    with (folder / "waiting").open("w") as line:
        fcntl.flock(line, fcntl.LOCK_SH)
        while True:
            if take(folder):
                return True
            now = time.monotonic()
            if now >= until:
                return False
            if now - checked > 5:
                checked = now
                with alone(folder):
                    if not answers(told_of(folder)):
                        return False
            time.sleep(0.3)


if __name__ == "__main__":
    serve(Path(sys.argv[1]), "private" in sys.argv[2:])
