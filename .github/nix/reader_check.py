"""Uses the installed Goose desktop app with a screen reader and the keyboard alone.

Usage: reader_check.py orca|linda GOOSE_PACKAGE REPORT_DIRECTORY READER_COMMAND...

The screen reader speaks through a real Speech Dispatcher, whose voice is this
same file (--speech-module): it writes down what it is told to say. Every key is
a key press of the X server, and after each one the log says what was heard.
What the page really shows is read through AT-SPI in a process of its own
(--page), so that a silent page is not taken for an empty one.
"""

import html
import http.server
import json
import os
import pathlib
import re
import select
import shutil
import signal
import subprocess
import sys
import threading
import time

MS_PER_CHARACTER = 10
ANSWER = "The answer from the test server is forty two."


class Voice:
    """A Speech Dispatcher module. Each text takes its time and reports its index
    marks, which reading a whole page waits for, and it can be cut off."""

    def __init__(self, log):
        self.log = open(log, "a", encoding="utf-8", buffering=1)
        self.pending, self.due, self.number = b"", [], 0

    def write(self, **what):
        self.log.write(json.dumps({"t": time.monotonic(), "n": self.number, **what}) + "\n")

    @staticmethod
    def answer(*lines):
        sys.stdout.buffer.write(("\n".join(lines) + "\n").encode())
        sys.stdout.buffer.flush()

    def line(self):
        while b"\n" not in self.pending:
            wait = max(0.0, self.due[0][0] - time.monotonic()) if self.due else None
            if select.select([sys.stdin.buffer.raw], [], [], wait)[0]:
                data = sys.stdin.buffer.raw.read(65536)
                if not data:
                    sys.exit(0)
                self.pending += data
                continue
            _, mark = self.due.pop(0)
            if mark is None:
                self.write(event="end")
                self.answer("702 END")
            else:
                self.answer(f"700-{mark}", "700 INDEX MARK")
        first, self.pending = self.pending.split(b"\n", 1)
        return first.decode("utf-8", "replace")

    def block(self):
        lines, held, self.due = [], self.due, []
        while (line := self.line()) != ".":
            lines.append(line[1:] if line.startswith("..") else line)
        self.due = held
        return "\n".join(lines)

    def speak(self, kind):
        self.answer("202 OK RECEIVING MESSAGE")
        said, moment, due = "", time.monotonic(), []
        for part in re.split(r"(<mark\b[^>]*>)", self.block()):
            if part.startswith("<mark"):
                due.append((moment, re.search(r"name=[\"']([^\"']*)", part).group(1)))
                continue
            text = html.unescape(re.sub(r"<[^>]*>", "", part))
            said += text
            moment += len(text) * MS_PER_CHARACTER / 1000
        self.number += 1
        self.write(event="say", kind=kind, text=said)
        self.answer("200 OK SPEAKING", "701 BEGIN")
        self.due = [*due, (moment, None)]

    def run(self):
        while (line := self.line()) != "QUIT":
            if line == "INIT":
                self.answer("299-ready", "299 OK LOADED SUCCESSFULLY")
            elif line in ("SPEAK", "CHAR", "KEY", "SOUND_ICON"):
                self.speak(line)
            elif line in ("STOP", "PAUSE"):
                if self.due:
                    self.due = []
                    self.write(event="stop")
                    self.answer("703 STOP" if line == "STOP" else "704 PAUSE")
            elif line.startswith("LIST VOICES"):
                self.answer("200-Recorder\ten-US\tnone", "200 OK VOICE LIST SENT")
            elif line == "SET":
                self.answer("203 OK RECEIVING SETTINGS")
                self.block()
                self.answer("203 OK SETTINGS RECEIVED")
            elif line == "AUDIO":
                self.answer("207 OK RECEIVING AUDIO SETTINGS")
                # It needs no sound device, so the server must not offer its own.
                server = "audio_output_method=server" in self.block()
                self.answer("300 MODULE ERROR" if server else "203 OK AUDIO INITIALIZED")
            elif line == "LOGLEVEL":
                self.answer("207 OK RECEIVING LOGLEVEL SETTINGS")
                self.block()
                self.answer("203 OK LOGLEVEL SET")
            elif line.startswith("DEBUG"):
                self.answer("200 OK DEBUGGING")
            else:
                self.answer("300 ERR UNKNOWN COMMAND")
        self.answer("210 OK QUIT")


def print_page(process):
    """Every accessible object of the app with this process ID, as JSON lines."""
    import gi

    gi.require_version("Atspi", "2.0")
    from gi.repository import Atspi, GLib

    desktop = Atspi.get_desktop(0)
    applications = [desktop.get_child_at_index(i) for i in range(desktop.get_child_count())]
    stack = [app for app in applications if app is not None and app.get_process_id() == process]
    while stack:
        node = stack.pop()
        try:
            states = node.get_state_set()
            text = node.get_text_iface() if node.get_role_name() == "entry" else None
            print(
                json.dumps(
                    {
                        "role": node.get_role_name(),
                        "name": (node.get_name() or "").strip(),
                        "focused": states.contains(Atspi.StateType.FOCUSED),
                        "enabled": states.contains(Atspi.StateType.ENABLED),
                        "text": Atspi.Text.get_text(text, 0, -1) if text else "",
                    }
                )
            )
            children = [node.get_child_at_index(i) for i in range(node.get_child_count())]
        except GLib.Error:
            continue
        stack.extend(child for child in reversed(children) if child is not None)


class Model(http.server.BaseHTTPRequestHandler):
    """Stands in for Ollama on this machine: one model, and one answer."""

    requests = []

    def send(self, body, kind="application/json"):
        self.send_response(200)
        self.send_header("Content-Type", kind)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        self.requests.append(f"GET {self.path}")
        model = {"name": "check:latest", "model": "check:latest", "size": 1, "digest": "0"}
        listed = {"id": "check:latest", "object": "model"}
        self.send(json.dumps({"models": [model], "object": "list", "data": [listed]}).encode())

    def do_POST(self):
        asked = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))) or b"{}")
        self.requests.append(f"POST {self.path} stream={asked.get('stream')}")
        if "chat" not in self.path:
            shown = {"model_info": {"llama.context_length": 8192}, "capabilities": ["completion"]}
            self.send(json.dumps(shown).encode())
            return
        base = {"id": "check", "created": 0, "model": "check:latest"}
        usage = {"prompt_tokens": 1, "completion_tokens": 1, "total_tokens": 2}
        whole = {"role": "assistant", "content": ANSWER}
        if self.path.startswith("/api/"):
            self.send(json.dumps({"model": "check:latest", "message": whole, "done": True}).encode())
        elif not asked.get("stream"):
            choice = {"index": 0, "message": whole, "finish_reason": "stop"}
            self.send(
                json.dumps(
                    {**base, "object": "chat.completion", "choices": [choice], "usage": usage}
                ).encode()
            )
        else:
            chunks = [
                {"index": 0, "delta": {"role": "assistant", "content": word}, "finish_reason": None}
                for word in re.findall(r"\S+\s*", ANSWER)
            ] + [{"index": 0, "delta": {}, "finish_reason": "stop"}]
            lines = [
                {**base, "object": "chat.completion.chunk", "choices": [chunk]} for chunk in chunks
            ] + [{**base, "object": "chat.completion.chunk", "choices": [], "usage": usage}]
            text = "".join(f"data: {json.dumps(line)}\n\n" for line in lines) + "data: [DONE]\n\n"
            self.send(text.encode(), "text/event-stream")

    def log_message(self, *_):
        pass


# --------------------------------------------------------------------------

LINDA_SETTINGS = """schemaVersion = 25
[general]
	language = en
	playStartAndExitSounds = False
	showWelcomeDialogAtStartup = False
[speech]
	synth = speechDispatcher
[braille]
	display = noBraille
[keyboard]
	keyboardLayout = laptop
	NVDAModifierKeys = 7
[addonStore]
	automaticUpdates = disabled
	baseServerURL = http://127.0.0.1:1
"""
GOOSE_SETTINGS = "GOOSE_PROVIDER: ollama\nGOOSE_MODEL: check:latest\nGOOSE_TELEMETRY_ENABLED: false\n"
CONTROLS = {"button", "push button", "toggle button", "entry", "link", "check box", "combo box"}
CONTROLS |= {"radio button", "page tab", "switch", "slider", "spin button", "menu item"}

failures = []
started = []


def say(text):
    print(text, flush=True)


def check(passed, text):
    say(f"{'PASS' if passed else 'FAIL'}: {text}")
    if not passed:
        failures.append(text)
    return passed


def output(*command, timeout=30):
    done = subprocess.run([str(c) for c in command], capture_output=True, text=True, timeout=timeout)
    return done.stdout.strip()


def wait_for(probe, seconds):
    end = time.monotonic() + seconds
    while time.monotonic() < end:
        if found := probe():
            return found
        time.sleep(0.25)
    return probe()


def launch(command, log, **variables):
    with open(log, "ab") as written:
        process = subprocess.Popen(
            [str(c) for c in command],
            stdin=subprocess.DEVNULL,
            stdout=written,
            stderr=subprocess.STDOUT,
            env={**os.environ, **variables},
            start_new_session=True,
        )
    started.append(process)
    return process


def stop(process):
    if process.poll() is None:
        process.terminate()
        try:
            process.wait(15)
        except subprocess.TimeoutExpired:
            os.killpg(process.pid, signal.SIGKILL)
            process.wait()


class Ear:
    """What the voice was told to say, and what of it was cut off."""

    def __init__(self, work):
        self.record = work / "said.jsonl"
        self.record.touch()
        self.place = 0
        settings = work / "speechd"
        (settings / "modules").mkdir(parents=True)
        module = settings / "recorder"
        module.write_text(
            f"#!{shutil.which('bash')}\n"
            f"exec {sys.executable} {os.path.abspath(__file__)} --speech-module {self.record}\n"
        )
        module.chmod(0o755)
        (settings / "modules" / "recorder.conf").touch()
        (settings / "speechd.conf").write_text(
            f'LogLevel 3\nAudioOutputMethod "pulse"\nDefaultLanguage "en"\n'
            f'AddModule "recorder" "{module}" "recorder.conf"\nDefaultModule recorder\n'
        )
        socket = pathlib.Path(os.environ["XDG_RUNTIME_DIR"]) / "speech-dispatcher" / "speechd.sock"
        socket.parent.mkdir()
        launch(
            ["speech-dispatcher", "-s", "-t", "0", "-C", settings, "-L", work, "-P", work / "sd.pid"]
            + ["-c", "unix_socket", "-S", socket],
            work / "speech-dispatcher.out",
        )
        check(wait_for(socket.exists, 20), "Speech Dispatcher starts")

    def events(self):
        lines = self.record.read_text(encoding="utf-8").splitlines()
        return [json.loads(line) for line in lines if line.endswith("}")]

    def listen(self, least=1.0, silence=1.2, most=25):
        """Waits until nothing more is said, and returns what was said since the
        last time, each text with a note if it was cut off."""
        began = time.monotonic()
        while time.monotonic() - began < most:
            events = self.events()
            speaking = events and events[-1]["event"] == "say"
            last = events[-1]["t"] if events else 0
            now = time.monotonic()
            if now - began >= least and not speaking and now - last >= silence:
                break
            time.sleep(0.1)
        events = self.events()
        fresh, self.place = events[self.place :], len(events)
        cut = {event["n"] for event in events if event["event"] == "stop"}
        return [
            re.sub(r"\s+", " ", event["text"]).strip() + (" (cut off)" if event["n"] in cut else "")
            for event in fresh
            if event["event"] == "say" and event["text"].strip()
        ]


class Session:
    """The app, in a home folder of its own, and the keyboard."""

    def __init__(self, title, settings=""):
        say(f"\n== {title}")
        self.title = re.sub(r"\W+", "-", title).strip("-").lower()
        home = WORK / f"home-{len(started)}"
        config = home / ".config" / "goose" / "config.yaml"
        config.parent.mkdir(parents=True)
        if settings:
            config.write_text(settings)
        ear.listen(least=0.1)
        self.began = time.monotonic()
        self.app = launch(
            [PACKAGE / "bin" / "goose-desktop"], REPORT / f"{self.title}.console.log", HOME=str(home)
        )
        window = wait_for(lambda: output("xdotool", "search", "--onlyvisible", "--class", "goose"), 90)
        check(window, "goose opens a window")
        self.window = window.split()[0] if window else ""
        front = wait_for(lambda: output("xdotool", "getactivewindow") in window.split(), 10)
        if not front:
            say("note: the window manager did not bring it to the front by itself; Alt+Tab would")
            subprocess.run(["xdotool", "windowactivate", "--sync", self.window], timeout=20)

    def __enter__(self):
        return self

    def __exit__(self, *_):
        subprocess.run(["scrot", "--overwrite", REPORT / f"{self.title}.png"])
        with open(REPORT / f"{self.title}.page.txt", "w") as kept:
            for item in self.page():
                kept.write(f"{item['role']}: {item['name']}\n")
        stop(self.app)
        ear.listen()

    def page(self):
        typelibs = {**os.environ, "GI_TYPELIB_PATH": os.environ["PAGE_TYPELIBS"]}
        command = [sys.executable, __file__, "--page", str(self.app.pid)]
        try:
            done = subprocess.run(command, env=typelibs, capture_output=True, text=True, timeout=30)
        except subprocess.TimeoutExpired:
            say("note: the page could not be read within 30 seconds")
            return []
        if done.returncode:
            say(f"note: reading the page failed: {done.stderr[-500:]}")
        return [json.loads(line) for line in done.stdout.splitlines()]

    def shows(self, name):
        return any(name in item["name"] for item in self.page())

    def focus(self):
        """The innermost focused object that is no container, as (role, name)."""
        found = [
            (item["role"], item["name"] or "(NO NAME)")
            for item in self.page()
            if item["focused"] and item["role"] not in ("frame", "document web", "application")
        ]
        found = found[-1] if found else ("nothing", "")
        say(f"       focus: {' '.join(found)}")
        return found

    def heard(self, what, least=1.0, most=25):
        texts = ear.listen(least=least, most=most)
        say(f"  [{what}] " + (" | ".join(texts) if texts else "(silence)"))
        return " | ".join(texts)

    def press(self, keys, least=1.0, most=25, name=None):
        *held, key = keys.replace("ctrl", "Control_L").replace("shift", "Shift_L").split("+")
        for modifier in held:
            subprocess.run(["xdotool", "keydown", modifier], timeout=10)
        subprocess.run(["xdotool", "key", key], timeout=10)
        for modifier in reversed(held):
            subprocess.run(["xdotool", "keyup", modifier], timeout=10)
        return self.heard(name or keys, least, most)

    def until(self, keys, wanted, most):
        """Presses the same keys until wanted is heard."""
        for _ in range(most):
            if wanted.lower() in self.press(keys).lower():
                return True
        return False

    def tab_to(self, name, most=25):
        """Presses Tab until the focus is on the control with this name."""
        for _ in range(most):
            self.press("Tab")
            if self.focus()[1] == name:
                return True
        return False

    def write(self, text):
        return [self.press("space" if letter == " " else letter, least=0.6) for letter in text]


READER, PACKAGE, REPORT = None, None, None
WORK, ear = None, None
CONNECT, LOCAL = "Connect to a Provider", "Use a Local Model"
OPENED = "Add a custom provider"


def first_page():
    with Session("first start: what is said, and Tab") as goose:
        start = goose.heard("goose starts", least=12, most=60)
        titled = any(text.lower().startswith("goose") for text in start.split(" | "))
        check(titled, "the window's title is said")
        check("Welcome to goose" in start, "the heading of the welcome page is said")
        check("Connect an AI model provider" in start, "the text of the welcome page is said")
        tabs = [goose.press("Tab") for _ in range(4)] + [goose.press("shift+Tab")]
        goose.focus()
        # Known, and the app's own: the choices are no buttons (ProviderSelector.tsx).
        reached = CONNECT in " ".join(tabs)
        say(f"RESULT: Tab {'says' if reached else 'does NOT reach'} the choices of the welcome page")


def way(title, find, act, choice, opened):
    """One way to take a choice of the welcome page. Hands over the open app."""
    goose = Session(title)
    goose.heard("goose starts", least=12, most=60)
    find(goose, choice)
    goose.press(act, least=3)
    works = bool(wait_for(lambda: goose.shows(opened), 5))
    say(f"RESULT: {title}: {'WORKS' if works else 'DOES NOT WORK'}")
    return goose, works


def by_lines(goose, choice):
    goose.press("ctrl+Home")
    goose.until("Down", choice, 14)


def by_clickables(goose, choice):
    goose.press("ctrl+Home")
    goose.until("a", choice, 6)


def by_objects(goose, choice):
    if not goose.until("Insert+shift+bracketright", choice, 25):
        goose.until("Insert+shift+Down", choice, 12)


def set_up(goose):
    """From the open choice to the chat window, as a person who has Ollama."""
    say("  -- going on from there to the chat window")
    goose.focus()
    goose.write("ollama")
    goose.press("Down")
    goose.press("Up")
    goose.press("Return", least=3)
    for _ in range(12):
        goose.press("Tab")
        role, name = goose.focus()
        if role == "entry" and not any(i["focused"] and i["text"] for i in goose.page()):
            goose.write("http://localhost:11434")
        if name == "Continue":
            break
    if not check(name == "Continue", "Tab reaches Continue"):
        return
    goose.press("Return", least=5)
    if not check(goose.tab_to("Get Started", 10), "Tab reaches Get Started"):
        return
    goose.press("Return", least=5)
    check(goose.shows("New Chat"), "the set-up ends in the chat window, by keyboard alone")


def chat_window():
    with Session("chat window", GOOSE_SETTINGS) as goose:
        start = goose.heard("goose starts", least=12, most=60)
        check(start, "something is said when the chat window opens")
        goose.focus()
        controls = [item for item in goose.page() if item["role"] in CONTROLS]
        say(f"  {len(controls)} controls: " + "; ".join(
            f"{c['role']} {c['name'] or '(NO NAME)'}{'' if c['enabled'] else ' (disabled)'}"
            for c in controls
        ))

        say("  -- Tab through the window")
        said = {}
        for _ in range(len(controls) + 3):
            heard = goose.press("Tab")
            place = goose.focus()
            if place in said:
                break
            said[place] = heard
        named = {place[1]: heard for place, heard in said.items() if place[1] not in ("", "(NO NAME)")}
        silent = [name for name, heard in named.items() if name.lower() not in heard.lower()]
        check(len(named) >= 10 and not silent, f"Tab says each named control ({len(named)}); not: {silent}")

        say("  -- every button, in browse mode")
        goose.press("ctrl+Home")
        for _ in range(len(controls)):
            goose.press("b")

        say("  -- writing in the message box")
        goose.press("ctrl+Home")
        goose.press("e")
        goose.press("Return")
        goose.focus()
        echo = goose.write("hello there")
        check(
            all(letter in heard.lower() for letter, heard in zip("hello", echo, strict=False)),
            "each letter typed is said",
        )
        goose.press("BackSpace")
        goose.press("Home")
        goose.press("ctrl+Right")
        goose.press("Tab")
        goose.focus()
        goose.press("shift+Tab")

        say("  -- sending it, and the answer")
        goose.focus()
        goose.press("End")
        answer = goose.press("Return", least=12, most=40)
        shown = goose.shows("forty two")
        check(shown, "the answer is on the page")
        say(f"RESULT: the answer is {'said by itself' if 'forty two' in answer else 'NOT said by itself'}")

        for name in ("Settings", "Extensions", "Session History", "Recipes", "Skills", "Apps", "Scheduler"):
            say(f"  -- the page {name}")
            if not goose.tab_to(name):
                say(f"RESULT: Tab does not reach {name}")
                continue
            heard = goose.press("Return", least=4)
            say(f"RESULT: opening {name}: {'said: ' + heard if heard else 'NOTHING is said'}")
            goose.press("h")
        say("  -- Settings, further in")
        if goose.tab_to("Settings"):
            goose.press("Return", least=4)
            for _ in range(12):
                goose.press("Tab")
                goose.focus()


def main():
    global READER, PACKAGE, REPORT, WORK, ear
    READER, PACKAGE, REPORT = sys.argv[1], pathlib.Path(sys.argv[2]), pathlib.Path(sys.argv[3])
    WORK = pathlib.Path(os.environ["TMPDIR"])
    launch(["marco", "--no-composite", "--sm-disable"], WORK / "marco.log")
    model = http.server.ThreadingHTTPServer(("127.0.0.1", 11434), Model)
    threading.Thread(target=model.serve_forever, daemon=True).start()

    ear = Ear(WORK)
    log = WORK / f"{READER}.log"
    command = sys.argv[4:]
    if READER == "linda":
        settings = WORK / "linda"
        settings.mkdir()
        (settings / "nvda.ini").write_text(LINDA_SETTINGS)
        command += ["-c", settings, "-f", log, "-l", "12", "--disable-addons"]
    else:
        command += ["--debug-file", log]
    reader = launch(command, WORK / "reader.out")
    first = wait_for(ear.events, 90)
    say(f"  [{READER} starts] " + " | ".join(ear.listen(least=5)))
    if not check(first and reader.poll() is None, f"{READER} starts and speaks through Speech Dispatcher"):
        return

    first_page()
    ways = {
        "linda": [
            ("browse mode: Down, then Enter", by_lines, "Return"),
            ("browse mode: Down, then Space", by_lines, "space"),
            ("object navigation, then Insert+Enter", by_objects, "Insert+Return"),
        ],
        "orca": [
            ("browse mode: Down, then Enter", by_lines, "Return"),
            ("browse mode: A for the next clickable, then Enter", by_clickables, "Return"),
            ("browse mode: Down, then Insert+Control+Enter", by_lines, "Insert+ctrl+Return"),
            ("browse mode: Down, then keypad Divide", by_lines, "KP_Divide"),
        ],
    }[READER]
    working = []
    for title, find, act in ways:
        goose, works = way(title, find, act, CONNECT, OPENED)
        with goose:
            if works and not working:
                set_up(goose)
        if works:
            working.append((title, find, act))
    check(working, f"a person can go on from the welcome page: {[title for title, _, _ in working]}")
    if working:
        title, find, act = working[0]
        goose, works = way(f"local model, {title}", find, act, LOCAL, "odel")
        with goose:
            goose.heard("waiting", least=8)
            for _ in range(6):
                goose.press("Tab")
                goose.focus()

    chat_window()
    check(reader.poll() is None, f"{READER} still runs at the end")
    say("Requests to the stand-in for Ollama: " + ", ".join(sorted(set(Model.requests))))


if sys.argv[1] == "--speech-module":
    Voice(sys.argv[2]).run()
elif sys.argv[1] == "--page":
    print_page(int(sys.argv[2]))
else:
    try:
        main()
    finally:
        for process in reversed(started):
            stop(process)
        for name in ("said.jsonl", f"{READER}.log", "reader.out", "speech-dispatcher.log"):
            if (WORK / name).exists():
                shutil.copy(WORK / name, REPORT)
    if failures:
        sys.exit(f"{len(failures)} check(s) failed: " + "; ".join(failures))
    say("All checks passed.")
