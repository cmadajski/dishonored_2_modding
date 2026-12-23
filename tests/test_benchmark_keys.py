import pytest

from tools.benchmark_keys import KEYS, commands


def test_temporary_binding_lifecycle():
    desktop = [{"modmask": 64, "key": "F8", "description": "desktop"},
               {"modmask": 1, "key": "F2", "description": "logger"}]
    own = [{"modmask": 64, "key": key, "description": f"D2 stock: {action}"}
           for key, action in KEYS.items()]
    install = commands(desktop, True)
    assert len(install) == len(KEYS)
    assert all("hl.bind(" in cmd and "benchmark_keys.py" in cmd for cmd in install)
    assert commands(desktop + own, True) == []
    assert commands(desktop + own, False) == [f'hl.unbind("SUPER + {key}")' for key in KEYS]
    assert commands(desktop, False) == []


def test_do_not_replace_or_remove_conflicting_shortcut():
    other = {"key": "F6", "modmask": 64, "description": "someone else's binding"}
    with pytest.raises(ValueError, match="already bound"):
        commands([other], True)
    assert commands([other, dict(other, description="D2 stock: VRAM 80s")], False) == []
