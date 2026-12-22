"""Sessy-generatie via scripts/release_sessy.py."""
import importlib.util
import subprocess
import sys

import yaml
from conftest import ROOT

SCRIPT = ROOT / "scripts" / "release_sessy.py"


def _mod():
    spec = importlib.util.spec_from_file_location("release_sessy", SCRIPT)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def test_check_runs_clean(tmp_path):
    out = tmp_path / "sessy.yaml"  # bestaat niet -> volledige diff, schrijft niets
    r = subprocess.run([sys.executable, str(SCRIPT), "--check", "--out", str(out)],
                       capture_output=True, text=True)
    assert r.returncode == 0, r.stderr or r.stdout
    assert not out.exists()


def test_generated_is_valid_yaml_without_marstek_terms():
    m = _mod()
    t = m.convert(m.MARSTEK.read_text(encoding="utf-8"))
    class L(yaml.SafeLoader):
        pass
    L.add_constructor("!input", lambda l, n: l.construct_scalar(n))
    d = yaml.load(t, Loader=L)
    assert d["blueprint"]["name"].startswith("Sessy")
    for w in ("rs485", "setpointcharge", "marstek_modbus"):
        assert w not in t.lower()


def test_setpoint_logic_identical_to_marstek():
    """De setpoint-berekening moet 1:1 overgenomen zijn."""
    m = _mod()
    src = m.MARSTEK.read_text(encoding="utf-8")
    out = m.convert(src)
    a, b = "              setpoint: >", "  - choose:\n      - conditions:\n          - condition: template\n            value_template: \"{{ debug }}\""
    seg = lambda t: t[t.index(a):t.index(b, t.index(a))]
    assert seg(src) == seg(out)
