"""Intent: the owner could not open a page on another computer once the session that made it had closed: the page handed to them
stays up after the task that made it ends, until `--stop` or a day without use."""

import itertools
import json
import os
import plistlib
import shutil
import signal
import subprocess
import sys
import time
from pathlib import Path
from types import SimpleNamespace

import pytest
from conftest import SKILL

import desk

mac = pytest.mark.skipif(sys.platform != "darwin", reason="asks launchd and lsof")


@pytest.fixture
def page(example, tmp_path):
    """The real command, run from a task's own folder, its page kept out of the user's cache; taken down at the end."""
    task, figure = tmp_path / "task", example("temperature")
    task.mkdir()
    env = {**os.environ, "XDG_CACHE_HOME": str(tmp_path / "cache")}

    def notes(*extra, cwd=task):
        done = subprocess.run([sys.executable, str(SKILL / "scripts" / "figure.py"), "notes", str(figure), "--private", "--no-open", *extra],
                              cwd=cwd, env=env, capture_output=True, text=True, timeout=60)
        assert done.returncode == 0, done.stderr
        return done.stdout

    def told():
        [file] = (tmp_path / "cache").glob("figure-style/notes/*/desk.json")
        return json.loads(file.read_text())

    yield notes, told, task
    notes("--stop", cwd=tmp_path)


def working_folder(pid: int) -> Path:
    out = subprocess.run(["lsof", "-a", "-p", str(pid), "-d", "cwd", "-Fn"], capture_output=True, text=True, check=True).stdout
    return Path(next(line[1:] for line in out.splitlines() if line.startswith("n")))


def loaded(job: str) -> bool:
    return not subprocess.run(["launchctl", "print", f"gui/{os.getuid()}/{job}"], capture_output=True, check=False).returncode


@mac
def test_a_page_that_stays_holds_nothing_of_the_task_and_outlives_its_folder(page):
    notes, told, task = page
    link = notes("--stay").splitlines()[0]
    first = told()
    # A task's end takes every program still working in its folder, then the folder.
    assert not working_folder(first["pid"]).is_relative_to(task.resolve())
    shutil.rmtree(task)
    assert loaded(first["job"]) and desk.answers(first)

    # A later round, without the flag, leaves the same job serving the same link.
    assert notes(cwd=task.parent).splitlines()[0] == link
    assert told()["pid"] == first["pid"]


@mac
def test_stop_takes_away_the_job_and_its_server(page):
    notes, told, _ = page
    notes("--stay")
    first = told()
    notes("--stop")
    assert not loaded(first["job"]) and not desk.answers(first)


@mac
def test_a_job_whose_server_has_ended_is_started_again_at_the_same_link(page):
    notes, told, _ = page
    link = notes("--stay").splitlines()[0]
    first = told()
    # As after its day without use: the server is gone and the job is still loaded.
    os.kill(first["pid"], signal.SIGTERM)
    while desk.answers(first):
        time.sleep(0.05)
    assert notes("--stay").splitlines()[0] == link
    assert told()["pid"] != first["pid"] and desk.answers(told())


def test_tailscale_is_asked_as_its_command_when_the_environment_is_bare(tmp_path, monkeypatch):
    # What the program inside the macOS app did under launchd: without the variable it starts as the app and prints this.
    program = tmp_path / "Tailscale"
    program.write_text("""#!/bin/sh
if [ -z "$TAILSCALE_BE_CLI" ]; then echo 'The Tailscale GUI failed to start: Cannot run Tailscale GUI. Another instance is already running.'; exit 1; fi
echo '{"BackendState": "Running", "Self": {"DNSName": "studio.example.ts.net."}}'
""")
    program.chmod(0o755)
    monkeypatch.delenv("TAILSCALE_BE_CLI", raising=False)
    monkeypatch.setattr(desk, "TAILSCALE", (str(program),))
    assert desk.tailnet()["Self"]["DNSName"] == "studio.example.ts.net."


class Machine:
    """launchd and the processes of a computer, as far as desk.py asks them: which jobs are loaded and which servers run."""

    def __init__(self):
        self.jobs, self.servers, self.pids = {}, {}, itertools.count(100)

    def start(self, folder: Path) -> int:
        pid = next(self.pids)
        self.servers[pid] = folder
        told = desk.told_of(folder)
        desk.put(folder / "desk.json", json.dumps({**told, "port": told["port"] or 50000, "host": None, "private": True, "pid": pid}))
        return pid

    def run(self, command, **_):
        _, verb, *rest = command
        code = 0
        if verb == "bootstrap":
            plist = plistlib.loads(Path(rest[1]).read_bytes())
            assert plist["Label"] not in self.jobs, "launchd refuses a name it already holds"
            self.jobs[plist["Label"]] = self.start(Path(plist["ProgramArguments"][3]))
        elif verb == "bootout":
            self.servers.pop(self.jobs.pop(rest[0].rsplit("/", 1)[1], None), None)
        else:
            code = 0 if rest[0].rsplit("/", 1)[1] in self.jobs else 113
        return SimpleNamespace(returncode=code, stdout="", stderr="")

    def spawn(self, command, **_):
        self.start(Path(command[3]))
        return SimpleNamespace(stdout=SimpleNamespace(readline=lambda: "ready\n"))


EVENTS = ("notes", "notes --stay", "the server ends", "notes --stop")


def test_every_order_of_up_to_five_events_keeps_one_link_and_leaves_no_job_after_stop(tmp_path, monkeypatch):
    # The rule: a page once asked to stay is one job at one link until `--stop`, and `--stop` leaves no job and no server.
    monkeypatch.setattr(sys, "platform", "darwin")
    orders = [order for length in range(1, 6) for order in itertools.product(EVENTS, repeat=length)]
    for number, order in enumerate(orders):
        machine, figures = Machine(), [tmp_path / f"figure-{number}"]
        monkeypatch.setenv("XDG_CACHE_HOME", str(tmp_path / "cache"))
        monkeypatch.setattr(subprocess, "run", machine.run)
        monkeypatch.setattr(subprocess, "Popen", machine.spawn)
        monkeypatch.setattr(os, "kill", lambda pid, _, machine=machine: machine.servers.pop(pid))
        monkeypatch.setattr(desk, "answers", lambda told, machine=machine: told.get("pid") in machine.servers)
        stays, secret = False, None
        for event in order:
            if event == "the server ends":
                machine.servers.clear()
                continue
            if event == "notes --stop":
                desk.close_desk(figures)
                assert (machine.jobs, machine.servers) == ({}, {}), order
                stays, secret = False, None
                continue
            stays = stays or event == "notes --stay"
            told, _ = desk.open_desk(figures, "page", private=True, stay=event == "notes --stay")
            assert list(machine.servers) == [told["pid"]], order
            assert list(machine.jobs.values()) == ([told["pid"]] if stays else []), order
            assert told["secret"] == (secret or told["secret"]), order
            secret = told["secret"]
