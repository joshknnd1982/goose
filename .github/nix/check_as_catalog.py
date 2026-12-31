"""Checks this commit with Sona Community's own tools/check-program.py.

Usage: check_as_catalog.py CATALOG COMMIT

CATALOG is a copy of github.com/sona-linux/sona-community. Everything it checks
of a pull request is checked here, the whole build included, but for one thing:
that the commit is on the main branch or a tag, which can only be so later.
"""

import importlib.util
import json
import os
import pathlib
import subprocess
import sys
import tempfile
import time

catalog, commit = os.path.abspath(sys.argv[1]), sys.argv[2]
spec = importlib.util.spec_from_file_location("checker", f"{catalog}/tools/check-program.py")
checker = importlib.util.module_from_spec(spec)
spec.loader.exec_module(checker)

fetched = subprocess.run(
    ["nix", "flake", "prefetch", "--json", f"github:joshknnd1982/goose/{commit}"],
    check=True,
    stdout=subprocess.PIPE,
)
program = {
    "name": "goose-desktop",
    "about": "Goose, an AI agent that works on your computer: a desktop app for screen readers, and the goose command",
    "author": "AAIF and goose contributors; accessible version by joshknnd1982",
    "homepage": "https://github.com/joshknnd1982/goose",
    "source": {
        "type": "github",
        "owner": "joshknnd1982",
        "repo": "goose",
        "rev": commit,
        "hash": json.loads(fetched.stdout)["hash"],
    },
    "license": "Apache-2.0",
    "recipe": {"kind": "package.nix"},
}
print(json.dumps(program, indent=2), flush=True)

file = pathlib.Path(tempfile.mkdtemp()) / "goose-desktop.json"
file.write_text(json.dumps(program, indent=2) + "\n")
if checker.check_contents(program, file.name):
    root = checker.check_source(program)
    if root:
        checker.check_recipe_files(program, root, catalog)
if not checker.problems:
    began = time.monotonic()
    built = checker.check_build(program, str(file), catalog)
    print(f"The build took {(time.monotonic() - began) / 60:.1f} minutes.")
    if built:
        checker.check_output(built)
print("not checked  that the commit is on the main branch or a tag")
sys.exit(1 if checker.problems else 0)
