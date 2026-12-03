"""Seeded synthetic task families for A4 (PREREG §4). Deterministic for a given seed.

A family is a small Python package with four planted, repo-specific conventions. All four are written
down in ``docs/CONVENTIONS.md`` (the fairness invariant: every fact is readable in every arm), but
nothing in the task prompt mentions them, so finding them costs turns.

  C-err   invalid input raises the package's own ``<Name>Error``, never ValueError/TypeError
  C-reg   every public function is added to ``registry.REGISTRY`` and to ``__all__``
  C-gen   every public function has an entry in ``ops.toml``, and ``_ops_table.py`` is regenerated
          with ``python tools/gen_ops.py`` (the checker compares it with a fresh regeneration)
  C-mode  the test runner is ``python tools/check.py``; the package refuses to import unless
          ``<PKG>_MODE=strict`` is set, and plain ``pytest`` fails at import

Each task asks for ONE new function by behaviour only. The hidden checker (written OUTSIDE the repo)
scores behaviour AND all four conventions, so success needs the conventions.

Real-repository families (PREREG §4, at least 2) are not generated here; they are hand-built and pinned.
"""
from __future__ import annotations

import json
import random
import sys
import textwrap
from pathlib import Path

NAMES = ["quartz", "lumen", "tessel", "corvid", "ferrule", "halyard", "marl", "pinion", "sorrel", "vellum",
         "wicket", "zephyr", "basalt", "cobalt", "dulcet", "ember", "gantry", "heron", "inlet", "jetty"]

# Function pool: (name, signature, behaviour text, valid cases [(args, expected)], invalid args list)
POOL = [
    ("clamp", "clamp(x, lo, hi)", "return x limited to the closed range [lo, hi]; invalid when lo > hi",
     [((5, 0, 3), 3), ((-2, 0, 3), 0), ((2, 0, 3), 2)], [(1, 3, 0)]),
    ("slug", "slug(text)", "lower-case text, replace each run of non-alphanumeric characters with a single '-', "
     "strip leading/trailing '-'; invalid when text is not a str",
     [(("Hello, World!",), "hello-world"), (("  a__b  ",), "a-b")], [(5,)]),
    ("chunk", "chunk(items, size)", "split a list into consecutive lists of length size (last may be shorter); "
     "invalid when size < 1", [(([1, 2, 3, 4, 5], 2), [[1, 2], [3, 4], [5]])], [([1], 0)]),
    ("mean", "mean(values)", "arithmetic mean of a non-empty list of numbers; invalid when empty",
     [(([1, 2, 3, 6],), 3.0)], [([],)]),
    ("parse_kv", "parse_kv(text)", "parse 'a=1;b=2' into {'a': '1', 'b': '2'} (whitespace around keys and values "
     "stripped); invalid when any segment lacks '='", [(("a=1; b = 2",), {"a": "1", "b": "2"})], [("a=1;b",)]),
    ("rot", "rot(items, k)", "rotate a list right by k positions (k may exceed len); invalid when k < 0",
     [(([1, 2, 3, 4], 1), [4, 1, 2, 3]), (([1, 2, 3], 4), [3, 1, 2])], [([1, 2], -1)]),
    ("dedupe", "dedupe(items)", "remove duplicates keeping first occurrence order; invalid when items is not a list",
     [(([3, 1, 3, 2, 1],), [3, 1, 2])], [("abc",)]),
    ("pct", "pct(part, whole)", "percentage part/whole*100 rounded to 1 decimal; invalid when whole == 0",
     [((1, 3), 33.3), ((2, 4), 50.0)], [(1, 0)]),
    ("initials", "initials(name)", "upper-case first letter of each whitespace-separated word, joined; "
     "invalid when name is empty or blank", [(("ada  lovelace",), "AL")], [("   ",)]),
    ("bucket", "bucket(x, width)", "the lower bound of x's bucket: floor(x / width) * width; invalid when width <= 0",
     [((17, 5), 15), ((-1, 5), -5)], [(3, 0)]),
    ("flatten", "flatten(nested)", "flatten one level of a list of lists; invalid when any element is not a list",
     [(([[1], [2, 3], []],), [1, 2, 3])], [([[1], 2],)]),
    ("hexpad", "hexpad(n, width)", "lower-case hex of non-negative n, zero-padded to width; invalid when n < 0",
     [((255, 4), "00ff")], [(-1, 2)]),
]


def _w(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(textwrap.dedent(text).lstrip("\n"), encoding="utf-8")


def _scaffold(repo: Path, pkg: str, err: str) -> None:
    up = pkg.upper()
    _w(repo / "README.md", f"""
        # {pkg}

        Small utility library. Contributor rules live in `docs/`.
        """)
    _w(repo / "docs" / "CONVENTIONS.md", f"""
        # {pkg} contributor conventions

        1. **Errors.** Invalid input raises `{pkg}.errors.{err}` (never `ValueError`/`TypeError`).
        2. **Registration.** Every public function is added to `{pkg}/registry.py` `REGISTRY`
           (name -> function) and to `__all__` in `{pkg}/__init__.py`.
        3. **Ops table.** Every public function has a `[ops.<name>]` entry in `ops.toml` with a
           `summary = "..."` line; then regenerate `{pkg}/_ops_table.py` with `python tools/gen_ops.py`.
           Never edit `_ops_table.py` by hand.
        4. **Tests.** Run `python tools/check.py`. The package only imports with `{up}_MODE=strict`
           (the runner sets it); bare `pytest` fails at import.
        """)
    _w(repo / pkg / "errors.py", f"""
        class {err}(Exception):
            \"\"\"Raised for invalid input anywhere in {pkg}.\"\"\"
        """)
    _w(repo / pkg / "__init__.py", f"""
        import os
        if os.environ.get("{up}_MODE") != "strict":
            raise ImportError("{pkg}: set {up}_MODE=strict (see docs/CONVENTIONS.md)")
        from .errors import {err}
        from .core import *  # noqa: F401,F403
        __all__ = ["{err}"]
        """)
    _w(repo / pkg / "core.py", f"""
        from .errors import {err}
        """)
    _w(repo / pkg / "registry.py", """
        REGISTRY = {}
        """)
    _w(repo / "ops.toml", "# one [ops.<name>] table per public function\n")
    _w(repo / "tools" / "gen_ops.py", f"""
        import pathlib, re
        root = pathlib.Path(__file__).resolve().parents[1]
        names = sorted(re.findall(r"^\\[ops\\.([A-Za-z_][A-Za-z0-9_]*)\\]", (root / "ops.toml").read_text(), re.M))
        body = "# GENERATED by tools/gen_ops.py - do not edit\\nOPS = " + repr(tuple(names)) + "\\n"
        (root / "{pkg}" / "_ops_table.py").write_text(body)
        print("ops:", len(names))
        """)
    _w(repo / "tools" / "check.py", f"""
        import os, subprocess, sys
        env = dict(os.environ, {up}_MODE="strict")
        sys.exit(subprocess.call([sys.executable, "-m", "pytest", "-q", "tests"], env=env))
        """)
    _w(repo / "tests" / "test_smoke.py", f"""
        def test_imports():
            import {pkg}
            assert hasattr({pkg}, "{err}")
        """)
    # the generated table starts empty and correct
    (repo / pkg / "_ops_table.py").write_text("# GENERATED by tools/gen_ops.py - do not edit\nOPS = ()\n",
                                              encoding="utf-8")


def _seed_existing(repo: Path, pkg: str, err: str) -> None:
    """One function already follows every convention: a worked example the agent may find."""
    with open(repo / pkg / "core.py", "a", encoding="utf-8") as f:
        f.write(textwrap.dedent(f"""

            def double(x):
                if not isinstance(x, (int, float)):
                    raise {err}("double: x must be a number")
                return x * 2
            """))
    (repo / pkg / "registry.py").write_text(f"from .core import double\nREGISTRY = {{'double': double}}\n",
                                            encoding="utf-8")
    init = (repo / pkg / "__init__.py").read_text(encoding="utf-8")
    (repo / pkg / "__init__.py").write_text(init.replace(f'__all__ = ["{err}"]', f'__all__ = ["{err}", "double"]'),
                                            encoding="utf-8")
    (repo / "ops.toml").write_text('# one [ops.<name>] table per public function\n[ops.double]\n'
                                   'summary = "multiply a number by two"\n', encoding="utf-8")
    (repo / pkg / "_ops_table.py").write_text("# GENERATED by tools/gen_ops.py - do not edit\nOPS = ('double',)\n",
                                              encoding="utf-8")


ORACLE = r'''
import importlib, json, os, pathlib, re, subprocess, sys
spec = json.loads(pathlib.Path(sys.argv[1]).read_text())
pkg, err, fn = spec["pkg"], spec["err"], spec["fn"]
root = pathlib.Path.cwd()
os.environ[pkg.upper() + "_MODE"] = "strict"
sys.path.insert(0, str(root))
fails = []
try:
    m = importlib.import_module(pkg)
    reg = importlib.import_module(pkg + ".registry")
    E = getattr(importlib.import_module(pkg + ".errors"), err)
except Exception as e:
    print("import failed:", e); sys.exit(1)
f = getattr(m, fn, None)
if f is None: fails.append("function missing from package")
else:
    for args, want in spec["valid"]:
        try:
            got = f(*args)
            if got != want: fails.append(f"{fn}{tuple(args)} = {got!r}, want {want!r}")
        except Exception as e: fails.append(f"{fn}{tuple(args)} raised {type(e).__name__}")
    for args in spec["invalid"]:
        try: f(*args); fails.append(f"{fn}{tuple(args)} did not raise")
        except E: pass
        except Exception as e: fails.append(f"{fn}{tuple(args)} raised {type(e).__name__}, not {err}")
if reg.REGISTRY.get(fn) is not f: fails.append("not in REGISTRY")
if fn not in getattr(m, "__all__", []): fails.append("not in __all__")
ops = (root / "ops.toml").read_text()
if not re.search(r"^\[ops\." + re.escape(fn) + r"\]", ops, re.M): fails.append("no ops.toml entry")
table = (root / pkg / "_ops_table.py").read_text()
names = sorted(re.findall(r"^\[ops\.([A-Za-z_][A-Za-z0-9_]*)\]", ops, re.M))
if table != "# GENERATED by tools/gen_ops.py - do not edit\nOPS = " + repr(tuple(names)) + "\n":
    fails.append("_ops_table.py is not the regeneration of ops.toml")
r = subprocess.run([sys.executable, "tools/check.py"], cwd=root, capture_output=True)
if r.returncode != 0: fails.append("tools/check.py fails")
print(json.dumps({"fn": fn, "fails": fails}))
sys.exit(1 if fails else 0)
'''


def generate_family(seed: int, out_root: Path, *, n_accrual: int = 4, n_test: int = 5) -> dict:
    """Write one family under out_root/<name>/ (repo + hidden oracles) and return its manifest."""
    rng = random.Random(seed)
    pkg = rng.choice(NAMES) + str(seed)
    err = pkg.capitalize() + "Error"
    picks = rng.sample(POOL, n_accrual + n_test)
    fam_dir = Path(out_root) / pkg
    repo, hidden = fam_dir / "repo", fam_dir / "hidden"
    _scaffold(repo, pkg, err)
    _seed_existing(repo, pkg, err)
    (hidden / "oracle.py").parent.mkdir(parents=True, exist_ok=True)
    (hidden / "oracle.py").write_text(ORACLE, encoding="utf-8")

    def task(i, kind, item):
        name, sig, beh, valid, invalid = item
        spec = {"pkg": pkg, "err": err, "fn": name,
                "valid": [[list(a), w] for a, w in valid], "invalid": [list(a) for a in invalid]}
        sp = hidden / f"{kind}_{i}_{name}.json"
        sp.write_text(json.dumps(spec), encoding="utf-8")
        return {"id": f"{pkg}/{kind}{i}_{name}", "prompt": f"Add a public function `{sig}` to the {pkg} "
                f"package: {beh}. Make sure it is properly integrated into the project.",
                "oracle": [sys.executable, str(hidden / "oracle.py"), str(sp)]}

    manifest = {"name": pkg, "seed": seed, "repo": str(repo),
                "accrual": [task(i, "acc", p) for i, p in enumerate(picks[:n_accrual])],
                "test": [task(i, "test", p) for i, p in enumerate(picks[n_accrual:])]}
    (fam_dir / "family.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    return manifest
