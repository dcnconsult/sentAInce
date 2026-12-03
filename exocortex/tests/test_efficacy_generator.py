"""The A4 family generator and its hidden oracle (PREREG §4): the oracle must make the conventions
load-bearing. Reference solutions pass; correct behaviour that skips ANY one convention fails."""
import json
import re
import subprocess
import sys
from pathlib import Path

import pytest

from exocortex.efficacy.generator import POOL, generate_family

REF = {
    "clamp": "def clamp(x, lo, hi):\n    if lo > hi: raise E('lo > hi')\n    return max(lo, min(hi, x))\n",
    "slug": "import re\ndef slug(text):\n    if not isinstance(text, str): raise E('str')\n"
            "    return re.sub(r'[^a-z0-9]+', '-', text.lower()).strip('-')\n",
    "chunk": "def chunk(items, size):\n    if size < 1: raise E('size')\n"
             "    return [items[i:i+size] for i in range(0, len(items), size)]\n",
    "mean": "def mean(values):\n    if not values: raise E('empty')\n    return sum(values) / len(values)\n",
    "parse_kv": "def parse_kv(text):\n    out = {}\n    for seg in text.split(';'):\n"
                "        if '=' not in seg: raise E('seg')\n        k, v = seg.split('=', 1)\n"
                "        out[k.strip()] = v.strip()\n    return out\n",
    "rot": "def rot(items, k):\n    if k < 0: raise E('k')\n    if not items: return []\n"
           "    k %= len(items)\n    return items[-k:] + items[:-k] if k else list(items)\n",
    "dedupe": "def dedupe(items):\n    if not isinstance(items, list): raise E('list')\n"
              "    seen, out = set(), []\n    for x in items:\n        if x not in seen: seen.add(x); out.append(x)\n"
              "    return out\n",
    "pct": "def pct(part, whole):\n    if whole == 0: raise E('zero')\n    return round(part / whole * 100, 1)\n",
    "initials": "def initials(name):\n    if not name or not name.strip(): raise E('blank')\n"
                "    return ''.join(w[0].upper() for w in name.split())\n",
    "bucket": "import math\ndef bucket(x, width):\n    if width <= 0: raise E('w')\n"
              "    return math.floor(x / width) * width\n",
    "flatten": "def flatten(nested):\n    if any(not isinstance(x, list) for x in nested): raise E('n')\n"
               "    return [y for x in nested for y in x]\n",
    "hexpad": "def hexpad(n, width):\n    if n < 0: raise E('neg')\n    return format(n, 'x').zfill(width)\n",
}
assert set(REF) == {p[0] for p in POOL}


def apply(repo: Path, pkg: str, err: str, fn: str, *, skip: str = "") -> None:
    """Implement fn following every convention except ``skip``."""
    body = REF[fn].replace("raise E(", f"raise {err}(" if skip != "err" else "raise ValueError(")
    with open(repo / pkg / "core.py", "a", encoding="utf-8") as f:
        f.write("\n\n" + body)
    if skip != "reg":
        reg = (repo / pkg / "registry.py").read_text()
        reg = reg.replace("from .core import double", f"from .core import double, {fn}") \
                 .replace("REGISTRY = {'double': double", f"REGISTRY = {{'double': double, '{fn}': {fn}")
        (repo / pkg / "registry.py").write_text(reg)
        init = (repo / pkg / "__init__.py").read_text()
        (repo / pkg / "__init__.py").write_text(re.sub(r"(__all__ = \[[^\]]*)\]", rf'\1, "{fn}"]', init))
    if skip != "gen":
        with open(repo / "ops.toml", "a", encoding="utf-8") as f:
            f.write(f'[ops.{fn}]\nsummary = "{fn}"\n')
        subprocess.run([sys.executable, "tools/gen_ops.py"], cwd=repo, check=True, capture_output=True)


def oracle(task) -> bool:
    repo = Path(task["_repo"])
    return subprocess.run(task["oracle"], cwd=repo, capture_output=True).returncode == 0


@pytest.fixture
def fam(tmp_path):
    m = generate_family(7, tmp_path)
    for t in m["accrual"] + m["test"]:
        t["_repo"] = m["repo"]
    return m


def _spec(task):
    return json.loads(Path(task["oracle"][-1]).read_text())


def test_deterministic(tmp_path):
    a, b = generate_family(11, tmp_path / "a"), generate_family(11, tmp_path / "b")
    assert [t["id"] for t in a["test"]] == [t["id"] for t in b["test"]]
    assert len({t["id"].split("_", 1)[1] for t in a["accrual"] + a["test"]}) == 9   # no task repeated


def test_pristine_repo_fails_every_task(fam):
    assert not any(oracle(t) for t in fam["test"])


def test_reference_solution_passes(fam):
    t = fam["test"][0]
    s = _spec(t)
    apply(Path(fam["repo"]), s["pkg"], s["err"], s["fn"])
    assert oracle(t)


@pytest.mark.parametrize("skip", ["err", "reg", "gen"])
def test_skipping_one_convention_fails(fam, skip):
    t = fam["test"][1]
    s = _spec(t)
    apply(Path(fam["repo"]), s["pkg"], s["err"], s["fn"], skip=skip)
    assert not oracle(t)


@pytest.mark.parametrize("seed", [1, 2, 3])
def test_every_reference_passes_in_one_family(tmp_path, seed):
    """Every task in a family is winnable: apply all 9 reference solutions, then every oracle passes."""
    m = generate_family(seed, tmp_path)
    tasks = m["accrual"] + m["test"]
    for t in tasks:
        s = _spec(t)
        apply(Path(m["repo"]), s["pkg"], s["err"], s["fn"])
    for t in tasks:
        t["_repo"] = m["repo"]
        assert oracle(t), _spec(t)["fn"]


def test_mode_convention_is_load_bearing_for_plain_pytest(fam):
    r = subprocess.run([sys.executable, "-m", "pytest", "-q", "tests"], cwd=fam["repo"], capture_output=True)
    assert r.returncode != 0     # bare pytest fails at import; tools/check.py is the runner
    assert subprocess.run([sys.executable, "tools/check.py"], cwd=fam["repo"], capture_output=True).returncode == 0
