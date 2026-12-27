"""#209: the integration harness (stealth-check/t_abx.py) counts toward a command only what the probe page logged after
the command started. The previous command's last keyup or mousedown can reach the page a few hundred ms before the next
command starts; the #164 V1 and RV1 checks failed whenever it did."""
import importlib.util
import json
import sys
from pathlib import Path

import pytest

HARNESS = Path(__file__).resolve().parents[2] / "stealth-check" / "t_abx.py"
T0, T1 = 1_800_000_000.0, 1_800_000_002.0
PREV = T0 * 1000 - 250


@pytest.fixture
def t(tmp_path, monkeypatch):
    """A fresh copy of the harness module: no CLI args from pytest, scratch dirs under tmp_path."""
    monkeypatch.setattr(sys, "argv", [str(HARNESS)])
    monkeypatch.setenv("ABX_IT_BASE", str(tmp_path))
    spec = importlib.util.spec_from_file_location("t_abx_under_test", HARNESS)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def key(ty, k, el, wall):
    return {"ty": ty, "key": k, "code": f"Key{k.upper()}", "kc": 0, "sh": False, "meta": False, "rep": False,
            "t": wall - T0 * 1000 + 5000, "wall": wall, "el": el}


def press(el, wall):
    return {"el": el, "moves": 12, "movesEv": 12, "buttons": 1, "button": 0, "tr": True, "x": 10, "y": 10, "dx": 0.1,
            "dy": -0.2, "t": wall - T0 * 1000 + 5000, "wall": wall, "hold": 80, "upButtons": 0, "clicked": el,
            "vis": "visible", "focus": True}


def log_page(t, keys=(), clicks=()):
    line = {"pid": "p1", "page": "/index.html", "tag": "it", "wall": T1 * 1000 + 400, "fields": {},
            "x": {"keys": list(keys), "clicks": list(clicks)}}
    t.LOG.write_text(json.dumps(line) + "\n")


def command(t):
    return t.R(("type", "e75", "late"), 0, "ok\n", "", T0, T1)


def test_the_previous_commands_last_keyup_is_not_this_commands_key(t):
    own = [key(ty, k, "latefield2", T0 * 1000 + 900 + 40 * i)
           for i, (ty, k) in enumerate([("d", "l"), ("u", "l"), ("d", "a"), ("u", "a"),
                                        ("d", "t"), ("u", "t"), ("d", "e"), ("u", "e")])]
    log_page(t, keys=[key("u", "e", "latefield", PREV)] + own)
    assert [(k["ty"], k["key"], k["el"]) for k in t.keys_in(command(t))] == [(k["ty"], k["key"], k["el"]) for k in own]


def test_the_previous_commands_last_mousedown_is_not_this_commands_click(t):
    log_page(t, clicks=[press("lateicon", PREV), press("lateicon2", T0 * 1000 + 700)])
    assert [c["el"] for c in t.clicks_in(command(t))] == ["lateicon2"]
