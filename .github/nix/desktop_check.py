"""Starts the packaged Goose desktop app and reads it as a screen reader does.

Usage: desktop_check.py PACKAGE REPORT_DIRECTORY

Starts it twice: as new, on its welcome page, and with a provider chosen, in its
chat window. Fails unless both open, the backend runs from the package, their
contents can be read through AT-SPI, and Tab moves the focus between named
controls in the chat window. No screen reader is running, so this shows what the
package does without help from one.
"""

import faulthandler
import pathlib
import shutil
import subprocess
import sys
import time

import gi

gi.require_version("Atspi", "2.0")
from gi.repository import Atspi, GLib  # noqa: E402

PACKAGE = pathlib.Path(sys.argv[1])
REPORT = pathlib.Path(sys.argv[2])
CONTROLS = {
    "button",
    "check box",
    "combo box",
    "entry",
    "link",
    "menu item",
    "page tab",
    "push button",
    "radio button",
    "slider",
    "spin button",
    "switch",
    "toggle button",
}
CONTAINERS = {"application", "document web", "frame", "panel", "scroll pane"}
failures = []


def say(text):
    print(text, flush=True)


def check(passed, text):
    say(f"{'PASS' if passed else 'FAIL'}: {text}")
    if not passed:
        failures.append(text)
    return passed


def output(*command):
    return subprocess.run(command, capture_output=True, text=True).stdout.strip()


def wait_for(probe, seconds):
    end = time.monotonic() + seconds
    while time.monotonic() < end:
        found = probe()
        if found:
            return found
        time.sleep(1)
    return probe()


def nodes(root):
    """Every accessible object under root, as (object, role, name)."""
    stack = [root]
    seen = 0
    while stack and seen < 5000:
        node = stack.pop()
        try:
            node.clear_cache()
            role, name = node.get_role_name(), (node.get_name() or "").strip()
            children = [node.get_child_at_index(i) for i in range(node.get_child_count())]
        except GLib.Error:
            continue
        seen += 1
        yield node, role, name
        stack.extend(child for child in reversed(children) if child is not None)


def applications():
    """Every application on the accessibility bus, as (object, name, process)."""
    desktop = Atspi.get_desktop(0)
    desktop.clear_cache()
    found = []
    for index in range(desktop.get_child_count()):
        try:
            application = desktop.get_child_at_index(index)
            if application is not None:
                found.append((application, application.get_name(), application.get_process_id()))
        except GLib.Error:
            continue
    return found


def page(application):
    return {(role, name) for _, role, name in nodes(application)}


def controls(application):
    return [(role, name) for _, role, name in nodes(application) if role in CONTROLS]


def focused(application):
    found = None
    for node, role, name in nodes(application):
        try:
            if role not in CONTAINERS and node.get_state_set().contains(Atspi.StateType.FOCUSED):
                found = (role, name)
        except GLib.Error:
            continue
    return found


def press_tab(application, window, times):
    """What has the focus after each press of Tab."""
    subprocess.run(["xdotool", "windowactivate", "--sync", window], timeout=20)
    stops = []
    say("Focus after each press of Tab:")
    for _ in range(times):
        subprocess.run(["xdotool", "key", "Tab"])
        time.sleep(1)
        stop = focused(application)
        stops.append(stop)
        say(f"  {stop[0]}: {stop[1] or '(NO NAME)'}" if stop else "  (nothing)")
    return stops


def start(title, inspect):
    """Starts the app, hands it to inspect, keeps what it wrote, and ends it."""
    say(f"\n== {title}")
    with open(REPORT / f"{title}.console.log", "w") as console:
        app = subprocess.Popen(
            [PACKAGE / "bin" / "goose-desktop"],
            stdin=subprocess.DEVNULL,
            stdout=console,
            stderr=subprocess.STDOUT,
        )
        try:
            window = wait_for(
                lambda: output("xdotool", "search", "--onlyvisible", "--class", "goose"), 120
            )
            check(bool(window), "a Goose window opened")
            # The launchers replace themselves with the app, so it has the
            # process number the first of them was given.
            application = wait_for(
                lambda: next(
                    (found for found, _, process in applications() if process == app.pid), None
                ),
                60,
            )
            check(application is not None, "AT-SPI lists the app")
            if window and application is not None:
                inspect(app, application, window.split()[0])
                with open(REPORT / f"{title}.accessible-tree.txt", "w") as tree:
                    for _, role, name in nodes(application):
                        tree.write(f"{role}: {name}\n")
        finally:
            subprocess.run(["scrot", "--overwrite", REPORT / f"{title}.png"])
            app.terminate()
            try:
                app.wait(20)
                say(f"The app ended with code {app.returncode} when asked to.")
            except subprocess.TimeoutExpired:
                app.kill()
                check(False, "the app ends within 20 seconds when asked to")


def first_start(app, application, window):
    say(output("xprop", "-id", window, "WM_CLASS", "_NET_WM_NAME"))
    say(f"Name on the accessibility bus: {application.get_name()}")

    # Linda names a program on a shared Electron after its app.asar, but only when
    # the arguments are separate. Chromium joins them with spaces, and then Linda
    # calls the program electron, and reads it as it reads Chromium.
    arguments = pathlib.Path(f"/proc/{app.pid}/cmdline").read_bytes().rstrip(b"\0").split(b"\0")
    say(f"Command line as Linda sees it, {len(arguments)} part(s): {arguments}")

    backend = wait_for(lambda: output("pgrep", "-af", "goose.* serve"), 30)
    say(f"Backend process: {backend}")
    check("/nix/store/" in backend, "the backend runs from the Nix store")

    check(
        wait_for(lambda: ("heading", "Welcome to goose") in page(application), 90),
        "the text of the welcome page can be read",
    )
    choices = {
        "Use a Local Model": "opens the list of models",
        "Connect to a Provider": "opens the list of providers",
    }
    for choice, opens in choices.items():
        stop = press_tab(application, window, 1)[0]
        if not check(stop and stop[1].startswith(choice), f"Tab reaches {choice}"):
            continue
        before = page(application)
        subprocess.run(["xdotool", "key", "Return"])
        new = wait_for(lambda before=before: page(application) - before, 10)
        say(f"New on the page after Enter: {sorted(new)}")
        check(new, f"Enter on {choice} {opens}")
        if choice == "Connect to a Provider":
            check(("button", "Add a custom provider") in page(application), "which can be read")


def chat(app, application, window):
    wait_for(lambda: sum(1 for _, name in controls(application) if name) >= 5, 90)
    found = controls(application)
    named = [control for control in found if control[1]]
    say(f"Controls: {len(found)}, with a name: {len(named)}")
    for role, name in found:
        say(f"  {role}: {name or '(NO NAME)'}")
    check(len(named) >= 5, "the chat window has at least five named controls")
    stops = press_tab(application, window, 10)
    check(
        len({stop for stop in stops if stop and stop[1]}) >= 3,
        "Tab moves the focus between named controls",
    )


def main():
    # Shows where it stands, and ends it, if it hangs.
    faulthandler.dump_traceback_later(600, exit=True)
    subprocess.Popen(["openbox"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    home = pathlib.Path.home()

    start("first-start", first_start)

    # With a provider chosen the app opens its chat window. Nothing is sent to
    # it: there is no such server here.
    settings = home / ".config" / "goose" / "config.yaml"
    settings.parent.mkdir(parents=True, exist_ok=True)
    settings.write_text(
        "GOOSE_PROVIDER: ollama\nGOOSE_MODEL: check\nGOOSE_TELEMETRY_ENABLED: false\n"
    )
    start("chat", chat)

    logs = home / ".config" / "Goose" / "logs"
    log = logs / "main.log"
    text = log.read_text(errors="replace") if log.is_file() else ""
    check(bool(text), "the app wrote its log")
    check("Setting up auto-updater" not in text, "the app does not start its own updater")
    if logs.is_dir():
        shutil.copytree(logs, REPORT / "logs", dirs_exist_ok=True)


main()
if failures:
    sys.exit(f"{len(failures)} check(s) failed")
say("All checks passed.")
