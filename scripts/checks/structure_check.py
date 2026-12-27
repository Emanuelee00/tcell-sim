"""Check a repository against the structure rules of its CLAUDE.md.

Those rules are deterministic -- entries in a folder, public functions in a file, nesting depth -- so a script
enforces them instead of a reader remembering them (working rule 8). Run it with `make structure`; `make check`
runs it too, so a commit cannot quietly break the shape of the tree.

It says what it does not check as well as what it does: counting public functions needs a parser, and it has one
only for Python. When a language it cannot parse appears in the tree it prints a note, so the choice to teach it
that language is made on purpose and not forgotten.
"""

import argparse
import ast
import re
import sys
from collections.abc import Iterator
from pathlib import Path

SKIP = frozenset(
    {
        "__pycache__",
        "target",
        "build",
        "assets",
        ".venv",
        "venv",
        "node_modules",
        "fixtures",
        "data",
        "dist",
        ".git",
        ".dart_tool",
    }
)
FORBIDDEN = frozenset({"utils", "misc", "common", "helpers", "shared"})
ENTRIES_AIM, ENTRIES_MAX = 5, 7
PUBLIC_AIM, PUBLIC_MAX = 5, 7
DEPTH_MAX = 3
LINES_AIM = 25

LANGUAGES = {
    ".py": "Python",
    ".rs": "Rust",
    ".R": "R",
    ".m": "Octave or MATLAB",
    ".js": "JavaScript",
    ".mjs": "JavaScript",
    ".ts": "TypeScript",
    ".tsx": "TypeScript",
    ".jsx": "JavaScript",
    ".go": "Go",
    ".java": "Java",
    ".rb": "Ruby",
    ".sh": "shell",
    ".jl": "Julia",
    ".c": "C",
    ".cpp": "C++",
    ".cs": "C#",
    ".kt": "Kotlin",
    ".swift": "Swift",
    ".php": "PHP",
    ".lua": "Lua",
    ".pl": "Perl",
    ".sql": "SQL",
    ".dart": "Dart",
}
PARSED = frozenset({".py", ".rs", ".dart"})
"""Languages whose public surface is counted: Python with its AST, Rust with the patterns below."""

SCRIPT_LANGUAGES = frozenset({".R", ".m"})
"""An analysis script has no public surface to count: it runs top to bottom (see the rules in CLAUDE.md)."""

# Rust, read with patterns and not a parser, because the repository has no Rust toolchain to ask. `pub fn` is
# unambiguous at the start of a line; a PyO3 extension exposes nothing with `pub` at all, so `#[pyfunction]` is
# counted too. It misses a function a macro generates, and counts a `pub fn` inside a private module.
RUST_PUBLIC = re.compile(r"^\s*pub (?:async )?fn \b|^\s*#\[pyfunction\]", re.M)

# Dart, also read with patterns: there is no Dart parser to call from Python. A declaration is public when it
# starts at column 0 (a class member is indented) and its name does not start with an underscore, which is what
# privacy means in Dart. It counts types and top-level functions; it misses an extension's members and counts a
# function returning a generic it cannot tell from a call. A top-level variable is not counted: a table of
# translations is data, and counting it would make every such file fail a rule about an API's size. A barrel
# file holding only `export` lines counts zero, which is right. Generated files nobody writes count zero too.
DART_PUBLIC = re.compile(
    r"^(?:abstract |final |sealed |base |interface |mixin )*(?:class|enum|extension|typedef|mixin)\s+(?!_)\w"
    # The first character must be a letter, not a space: a class member is indented, and a character class
    # that allowed the indentation counted every method in the file as a top-level function.
    r"|^(?!_)[A-Za-z][\w$<>?,\[\].]*(?:\s+|\s*>\s*)(?!_)\w+\s*\([^;\n]*\)\s*(?:async\s*)?[{=]",
    re.M,
)
GENERATED = (".g.dart", ".freezed.dart", ".mocks.dart", "_pb.dart")
"""A generated file is not a surface the project offers: nobody writes it and nobody reviews it."""

# A rule broken on purpose, with the reason it stands. Kept here, in git, so it is argued about in review and
# never silently added. Never waive a rule to make the check pass: waive it when the shape is right and the
# number is wrong.
# TOOLBOX: CONFIG BEGIN -- this project's own settings. Everything outside these markers is the
# toolbox's logic, which `toolbox_sync.py` compares, so a change there is seen instead of lost.
WAIVED: dict[tuple[str, str], str] = {
    # ("folder entries", "src/<package>"): "why this shape is right and the number is wrong",
    # ("surface not counted", "JavaScript"): "vendored third-party files, not a surface we offer",
}
# TOOLBOX: CONFIG END

Finding = tuple[str, str, str]
"""(level, rule, what): level is FAIL over a hard limit, note past an aim, waived when WAIVED holds it."""


def _roots(root: Path) -> list[Path]:
    """Return the top-level folders that hold code, so a new one is checked without editing this file."""
    out = []
    for d in sorted(root.iterdir()):
        if not d.is_dir() or d.name.startswith(".") or d.name in SKIP:
            continue
        if any(f.suffix in LANGUAGES for f in d.rglob("*") if f.is_file() and not any(p in SKIP for p in f.parts)):
            out.append(d)
    return out


def _code_dirs(root: Path) -> Iterator[Path]:
    """Yield ``root`` and every directory under it that is not skipped."""
    if not root.exists():
        return
    yield root
    for d in sorted(root.rglob("*")):
        if d.is_dir() and not any(p in SKIP for p in d.parts):
            yield d


def _entries(folder: Path) -> list[Path]:
    """Return a folder's code entries: files holding code, and sub-folders that hold some."""
    out = []
    for e in sorted(folder.iterdir()):
        if e.name in SKIP:
            continue
        not_a_wrapper = e.name not in {"__init__.py", "mod.rs", "conftest.py"}
        is_code = e.is_file() and e.suffix in {".py", ".rs"} and not_a_wrapper
        holds_code = e.is_dir() and any(any(e.rglob(f"*{ext}")) for ext in (".py", ".rs", ".dart"))
        if is_code or holds_code:
            out.append(e)
    return out


def _is_test(module: Path) -> bool:
    """True for a test file: its functions are cases, not a surface others call, so they are not counted."""
    return module.name.startswith("test_") or module.name == "conftest.py" or "tests" in module.parts


def _rust_public(module: Path) -> int:
    """Return how many items a Rust file exposes: `pub fn` plus anything PyO3 publishes."""
    return len(RUST_PUBLIC.findall(module.read_text(encoding="utf-8")))


def _dart_public(module: Path) -> int:
    """Return how many items a Dart file exposes: public top-level types and functions."""
    return len(DART_PUBLIC.findall(module.read_text(encoding="utf-8")))


def _public_functions(module: Path) -> list[ast.FunctionDef | ast.AsyncFunctionDef]:
    """Return the module-level functions a Python file lets others call."""
    tree = ast.parse(module.read_text(encoding="utf-8"))
    kinds = (ast.FunctionDef, ast.AsyncFunctionDef)
    return [n for n in tree.body if isinstance(n, kinds) and not n.name.startswith("_")]


def _long_functions(module: Path, limit: int) -> list[tuple[str, int, int]]:
    """Return ``(name, line, length)`` for every function in a file longer than ``limit`` lines."""
    tree = ast.parse(module.read_text(encoding="utf-8"))
    kinds = (ast.FunctionDef, ast.AsyncFunctionDef)
    return [
        (n.name, n.lineno, n.end_lineno - n.lineno)
        for n in ast.walk(tree)
        if isinstance(n, kinds) and n.end_lineno - n.lineno > limit
    ]


def _level(over_limit: bool, rule: str, what: str) -> str:
    """Return the level of one finding, taking WAIVED into account."""
    if (rule, what.split(":")[0]) in WAIVED:
        return "waived"
    return "FAIL" if over_limit else "note"


def languages(root: Path) -> dict[str, int]:
    """Return how many files of each language the tree holds, newest kind of worry first.

    Args:
        root: The repository root.

    Returns:
        Language name to file count, for every extension in ``LANGUAGES`` found outside the skipped folders.
    """
    found: dict[str, int] = {}
    for source in _roots(root):
        for f in source.rglob("*"):
            if f.is_file() and f.suffix in LANGUAGES and not any(p in SKIP for p in f.parts):
                found[LANGUAGES[f.suffix]] = found.get(LANGUAGES[f.suffix], 0) + 1
    return found


def check(root: Path, lines_limit: int = LINES_AIM * 2, depth_max: int = DEPTH_MAX) -> list[Finding]:
    """Return every rule the tree at ``root`` breaks, hard failures first.

    Args:
        root: The repository root.
        lines_limit: Report a function longer than this; the rule's aim is 25 lines.
        depth_max: How many levels are allowed under a source root. A project that prefers a deep tree to a
            wide folder raises it and says so in its own CLAUDE.md.

    Returns:
        One finding per broken rule, as ``(level, rule, what)``.
    """
    found: list[Finding] = []
    for source in _roots(root):
        for folder in _code_dirs(source):
            rel, n = str(folder.relative_to(root)), len(_entries(folder))
            if n > ENTRIES_AIM:
                found.append((_level(n > ENTRIES_MAX, "folder entries", rel), "folder entries", f"{rel}: {n}"))
            if folder.name in FORBIDDEN:
                found.append(("FAIL", "forbidden name", rel))
    for source in _roots(root):
        for module in sorted(source.rglob("*.py")):
            if any(p in SKIP for p in module.parts) or _is_test(module):
                continue
            rel, n = str(module.relative_to(root)), len(_public_functions(module))
            if n > PUBLIC_AIM:
                found.append((_level(n > PUBLIC_MAX, "public functions", rel), "public functions", f"{rel}: {n}"))
            for fname, line, length in _long_functions(module, lines_limit):
                found.append(("note", "function length", f"{rel}:{line} {fname}(): {length} lines"))
        for module in sorted(source.rglob("*.rs")):
            if any(p in SKIP for p in module.parts):
                continue
            rel, n = str(module.relative_to(root)), _rust_public(module)
            if n > PUBLIC_AIM:
                found.append((_level(n > PUBLIC_MAX, "public functions", rel), "public functions", f"{rel}: {n}"))
    for source in _roots(root):
        for module in sorted(source.rglob("*.dart")):
            if any(p in SKIP for p in module.parts) or module.name.endswith(GENERATED) or _is_test(module):
                continue
            rel, n = str(module.relative_to(root)), _dart_public(module)
            if n > PUBLIC_AIM:
                found.append((_level(n > PUBLIC_MAX, "public functions", rel), "public functions", f"{rel}: {n}"))
    for source in _roots(root):
        for module in sorted(source.rglob("*.py")):
            if any(p in SKIP for p in module.parts):
                continue
            depth = len(module.relative_to(source).parts) - 1
            if depth > depth_max:
                found.append(("FAIL", "depth", f"{module.relative_to(root)}: {depth} levels"))
    parsed = {LANGUAGES[ext] for ext in PARSED}
    scripts = {LANGUAGES[ext] for ext in SCRIPT_LANGUAGES}
    for language, count in languages(root).items():
        if language in parsed:
            continue
        why = "analysis scripts, nothing to count" if language in scripts else "no counter yet: add one or waive it"
        what = f"{language}: {count} files, {why}"
        found.append((_level(False, "surface not counted", what), "surface not counted", what))
    return sorted(found, key=lambda f: ({"FAIL": 0, "note": 1, "waived": 2}[f[0]], f[1], f[2]))


def _project_root() -> Path:
    """The nearest folder above this script that looks like a project root.

    Walked, not counted. These scripts used to assume they sat exactly one level under the root, and
    grouping `scripts/` into sub-folders broke that silently: the notebook was looked for inside
    `scripts/`, and the structure check started at the wrong tree. Several markers and not just
    `pyproject.toml`, because this script is copied into projects that are not Python.
    """
    markers = ("pyproject.toml", "package.json", "Cargo.toml", "pubspec.yaml", "go.mod", ".git")
    here = Path(__file__).resolve()
    for folder in here.parents:
        if any((folder / marker).exists() for marker in markers):
            return folder
    return here.parent.parent


def main() -> None:
    """Print every broken rule and exit 1 when a hard limit is broken."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=_project_root())
    parser.add_argument("--strict", action="store_true", help="fail on a missed aim too")
    parser.add_argument(
        "--depth",
        type=int,
        default=DEPTH_MAX,
        help="levels allowed under a source root; a project that prefers a deep tree raises it",
    )
    args = parser.parse_args()
    found = check(args.root, depth_max=args.depth)
    for level, rule, what in found:
        print(f"{level:6} {rule:20} {what}")
        if level == "waived":
            print(f"       {'':20} reason: {WAIVED[(rule, what.split(':')[0])]}")
    fails = [f for f in found if f[0] == "FAIL"]
    notes = [f for f in found if f[0] == "note"]
    print(
        f"structure: {len(fails)} over a limit, {len(notes)} past an aim, {len(found) - len(fails) - len(notes)} waived"
    )
    sys.exit(1 if fails or (args.strict and notes) else 0)


if __name__ == "__main__":
    main()
