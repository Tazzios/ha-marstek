"""Hulpfuncties: rekent de Jinja-templates uit de Marstek-blueprint door met nagebootste HA-states."""
import ast
from datetime import datetime
import re
from pathlib import Path

import jinja2
import pytest
import yaml
from jinja2.nativetypes import NativeEnvironment

ROOT = Path(__file__).resolve().parent.parent
BLUEPRINT = ROOT / "blueprints" / "marstek x range om blueprint.yaml"


class Input(str):
    """Marker voor een `!input naam` tag."""


def _loader():
    class L(yaml.SafeLoader):
        pass
    L.add_constructor("!input", lambda l, n: Input(l.construct_scalar(n)))
    return L


def load_blueprint(path=BLUEPRINT):
    return yaml.load(Path(path).read_text(encoding="utf-8"), Loader=_loader())


def input_defaults(bp):
    out = {}

    def walk(inputs):
        for k, v in (inputs or {}).items():
            if isinstance(v, dict) and "input" in v and "selector" not in v:
                walk(v["input"])
            else:
                out[k] = (v or {}).get("default")
    walk(bp["blueprint"]["input"])
    return out


def _env():
    env = jinja2.Environment(undefined=jinja2.StrictUndefined)
    env.tests["search"] = lambda v, p: re.search(p, str(v)) is not None
    return env


def _to_native(s):
    s = s.strip()
    try:
        return ast.literal_eval(s)
    except (ValueError, SyntaxError):
        return s


class HA:
    """Minimale HA-omgeving: states, attributes en device->entity mapping."""

    def __init__(self, states=None, attrs=None, devices=None):
        self.states = states or {}
        self.attrs = attrs or {}
        self.devices = devices or {}

    def globals(self):
        def is_number(v):
            try:
                float(v)
                return True
            except (TypeError, ValueError):
                return False
        return {
            "states": lambda e: self.states.get(e, "unknown"),
            "state_attr": lambda e, a: self.attrs.get(e, {}).get(a),
            "device_entities": lambda d: list(self.devices.get(d, [])),
            "is_number": is_number,
            "now": datetime.now,
        }


def render_vars(variables, ctx, ha):
    """Rekent een `variables:` blok in volgorde door, zoals HA."""
    env = _env()
    ctx = dict(ctx)
    for name, val in variables.items():
        if isinstance(val, str) and not isinstance(val, Input):
            t = env.from_string(val)
            ctx[name] = _to_native(t.render(**ha.globals(), **ctx))
        else:
            ctx[name] = val
    return ctx


def resolve_inputs(variables, inputs):
    return {k: (inputs[v] if isinstance(v, Input) else v) for k, v in variables.items()}


def find_variables(bp):
    """Alle `variables:` blokken (ook binnen choose/sequence), in documentvolgorde."""
    found = []

    def walk(node):
        if isinstance(node, dict):
            if "variables" in node and isinstance(node["variables"], dict):
                found.append(node["variables"])
            for v in node.values():
                walk(v)
        elif isinstance(node, list):
            for v in node:
                walk(v)
    walk(bp["actions"])
    return found


def block_with(bp, key):
    return next(b for b in find_variables(bp) if key in b)


@pytest.fixture(scope="session")
def bp():
    return load_blueprint()


@pytest.fixture
def run(bp):
    """run(inputs=..., ha=HA(...), setpoint_template='') -> context na alle berekeningen tot en met setpoint."""
    defaults = input_defaults(bp)
    top = bp["variables"]
    first, calc = block_with(bp, 'grid'), block_with(bp, 'corrected_net_load')
    sort, ents = block_with(bp, 'priority_offset'), block_with(bp, 'battery_soc_entity')

    def _run(ha=None, **overrides):
        ha = ha or HA()
        inputs = {**defaults, **overrides}
        ctx = render_vars(resolve_inputs(top, inputs), {}, ha)
        ctx = render_vars(resolve_inputs(first, inputs), ctx, ha)
        ctx["_grid_ok"] = ctx.get("grid") is not None
        if ctx["_grid_ok"]:
            ctx = render_vars(resolve_inputs(calc, inputs), ctx, ha)
            for blk in (sort, ents):
                ctx = render_vars(resolve_inputs(blk, inputs), ctx, ha)
        return ctx
    return _run


def grid_ha(grid=0.0, batteries_ac=(), unit="W", socs=None):
    """HA met grid-sensor en N accu's (ac-vermogen en optioneel SOC)."""
    states = {"sensor.grid": str(grid)}
    attrs = {"sensor.grid": {"unit_of_measurement": unit}}
    devices = {}
    for i, ac in enumerate(batteries_ac):
        d = f"dev{i}"
        devices[d] = [f"sensor.b{i}_ac_power", f"sensor.b{i}_state_of_charge"]
        states[f"sensor.b{i}_ac_power"] = str(ac)
        states[f"sensor.b{i}_state_of_charge"] = str((socs or {}).get(i, 50))
    return HA(states, attrs, devices), list(devices)
