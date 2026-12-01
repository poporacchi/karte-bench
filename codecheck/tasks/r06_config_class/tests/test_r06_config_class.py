import sys; sys.path.insert(0, ".")
import pytest
import agent_config as mod

TEXT = """
# OpenClaw agent
MODEL = gemma4:27b
OLLAMA_HOST=http://100.64.0.5:11434
EMPTY=
broken line without equals
"""


def test_load_and_get():
    mod.load_config(TEXT)
    assert mod.get("MODEL") == "gemma4:27b"
    assert mod.get("OLLAMA_HOST") == "http://100.64.0.5:11434"
    assert mod.get("EMPTY") == ""
    assert mod.get("NOPE") is None
    assert mod.get("NOPE", "x") == "x"


def test_require():
    mod.load_config(TEXT)
    assert mod.require("MODEL") == "gemma4:27b"
    with pytest.raises(KeyError):
        mod.require("NOPE")


def test_reload_replaces():
    mod.load_config("A=1")
    mod.load_config("B=2")
    assert mod.get("A") is None
    assert mod.get("B") == "2"


def test_struct_config_class():
    Config = getattr(mod, "Config", None)
    assert Config is not None
    c = Config.from_text(TEXT)
    assert isinstance(c, Config)
    assert c.get("MODEL") == "gemma4:27b"
    assert c.get("NOPE", 3) == 3
    assert c.require("EMPTY") == ""
    assert "MODEL" in c and "NOPE" not in c
    with pytest.raises(KeyError):
        c.require("NOPE")


def test_struct_instances_independent():
    a = mod.Config.from_text("A=1")
    b = mod.Config.from_text("B=2")
    assert a.get("A") == "1" and a.get("B") is None
    assert b.get("B") == "2" and b.get("A") is None


def test_struct_load_config_returns_instance():
    c = mod.load_config("X=9")
    assert isinstance(c, mod.Config)
    assert c.get("X") == "9" and mod.get("X") == "9"


def test_struct_no_module_dict_state():
    assert not isinstance(getattr(mod, "_CONFIG", None), dict)
