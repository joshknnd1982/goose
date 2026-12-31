"""Starts the packaged Goose desktop app and reads it as a screen reader does.

Usage: desktop_check.py PACKAGE REPORT_DIRECTORY

Fails unless the app opens a window, runs the backend from the package, exposes
named controls through AT-SPI, and moves the focus between named controls with
the Tab key. No screen reader is running, so this shows what the package does
without help from one.
"""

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
failures = []


def say(text):
    print(text, flush=True)


def check(passed, text):
    say(f"{'PASS' if passed else 'FAIL'}: {text}")
    if not passed:
        failures.append(text)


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


def controls(application):
    return [(role, name) for _, role, name in nodes(application) if role in CONTROLS]


def focused(application):
    found = None
    for node, role, name in nodes(application):
        try:
            if role in CONTROLS and node.get_state_set().contains(Atspi.StateType.FOCUSED):
                found = (role, name)
        except GLib.Error:
            continue
    return found


def main():
    subprocess.Popen(["openbox"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    console = open(REPORT / "console.log", "w")
    app = subprocess.Popen(
        [PACKAGE / "bin" / "goose-desktop"],
        stdin=subprocess.DEVNULL,
        stdout=console,
        stderr=subprocess.STDOUT,
    )
    try:
        inspect(app)
    finally:
        subprocess.run(["scrot", "--overwrite", REPORT / "screen.png"])
        app.terminate()
        try:
            app.wait(20)
            say(f"The app ended with code {app.returncode} when asked to.")
        except subprocess.TimeoutExpired:
            app.kill()
            say("The app did not end within 20 seconds and was killed.")
        console.close()
        logs = pathlib.Path.home() / ".config" / "Goose" / "logs"
        if logs.is_dir():
            shutil.copytree(logs, REPORT / "logs", dirs_exist_ok=True)


def inspect(app):
    window = wait_for(lambda: output("xdotool", "search", "--onlyvisible", "--class", "goose"), 120)
    check(bool(window), "a Goose window opened")
    if window:
        say(output("xprop", "-id", window.split()[0], "WM_CLASS", "_NET_WM_NAME"))
    check(app.poll() is None, "the app is still running")

    backend = wait_for(lambda: output("pgrep", "-af", "goose.* serve"), 30)
    say(f"Backend process: {backend}")
    check("/nix/store/" in backend, "the backend runs from the Nix store")

    # The launchers replace themselves with the app, so it has the process number
    # the first of them was given.
    application = wait_for(
        lambda: next((found for found, _, process in applications() if process == app.pid), None),
        60,
    )
    say(f"The app is process {app.pid}. Applications on the accessibility bus:")
    for _, name, process in applications():
        say(f"  {name or '(NO NAME)'}, process {process}")
    check(application is not None, "AT-SPI lists the app")
    if application is None:
        return
    say(f"Toolkit: {application.get_toolkit_name()}")

    wait_for(lambda: sum(1 for _, name in controls(application) if name) >= 3, 90)
    with open(REPORT / "accessible-tree.txt", "w") as tree:
        for _, role, name in nodes(application):
            tree.write(f"{role}: {name}\n")
    found = controls(application)
    named = [control for control in found if control[1]]
    say(f"Controls: {len(found)}, with a name: {len(named)}")
    for role, name in found:
        say(f"  {role}: {name or '(NO NAME)'}")
    check(len(named) >= 3, "the page has at least three named controls")

    if window:
        subprocess.run(["xdotool", "windowactivate", "--sync", window.split()[0]], timeout=20)
    stops = []
    for _ in range(8):
        subprocess.run(["xdotool", "key", "Tab"])
        time.sleep(1)
        stops.append(focused(application))
    say("Focus after each press of Tab:")
    for stop in stops:
        say(f"  {stop[0]}: {stop[1] or '(NO NAME)'}" if stop else "  (no control has the focus)")
    check(
        len({stop for stop in stops if stop and stop[1]}) >= 2,
        "Tab moves the focus between named controls",
    )

    log = pathlib.Path.home() / ".config" / "Goose" / "logs" / "main.log"
    text = log.read_text(errors="replace") if log.is_file() else ""
    check(bool(text), "the app wrote its log")
    check("Setting up auto-updater" not in text, "the app does not start its own updater")


main()
if failures:
    sys.exit(f"{len(failures)} check(s) failed")
say("All checks passed.")
