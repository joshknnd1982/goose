"""Checks that the goose program holds this repository's own instructions for
the model and its built-in skills, word for word.

Usage: check_fork_content.py GOOSE_PROGRAM
"""

import pathlib
import sys

program = pathlib.Path(sys.argv[1]).read_bytes()
source = pathlib.Path(__file__).parents[2] / "crates/goose/src"
files = sorted([*source.glob("prompts/*.md"), *source.glob("skills/builtins/*.md")])
missing = [file.name for file in files if file.read_bytes() not in program]
for file in files:
    print(f"{'MISSING' if file.name in missing else 'PASS'}: {file.relative_to(source)}")
sys.exit(1 if missing or not files else 0)
