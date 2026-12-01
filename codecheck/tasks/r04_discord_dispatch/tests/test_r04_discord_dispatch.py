import sys; sys.path.insert(0, ".")
import ast
import inspect
import bot_commands as mod
from bot_commands import handle_command


def test_basic_commands():
    assert handle_command("ping") == "pong"
    assert handle_command("echo", "こんにちは") == "こんにちは"
    assert handle_command("upper", "abc") == "ABC"
    assert handle_command("help") == "利用可能: echo, help, mmse, ping, upper, wol"


def test_mmse():
    assert handle_command("mmse", "28") == "MMSE 28点: 正常範囲"
    assert handle_command("mmse", " 21 ") == "MMSE 21点: 軽度低下"
    assert handle_command("mmse", "15") == "MMSE 15点: 中等度低下"
    assert handle_command("mmse", "5") == "MMSE 5点: 高度低下"
    assert handle_command("mmse", "x") == "数値を指定してください"


def test_wol():
    assert handle_command("wol", "Server1") == "server1 に WoL を送信しました"
    assert handle_command("wol", "nas") == "不明なホスト: nas"


def test_unknown():
    assert handle_command("dance", "x") == "不明なコマンド: dance"
    assert handle_command("", "") == "不明なコマンド: "


def test_struct_commands_dict():
    cmds = getattr(mod, "COMMANDS", None)
    assert isinstance(cmds, dict)
    assert set(cmds) == {"ping", "echo", "upper", "mmse", "wol", "help"}
    assert all(callable(f) for f in cmds.values())
    assert cmds["mmse"]("30") == "MMSE 30点: 正常範囲"


def test_struct_handle_command_no_if_chain():
    fn = ast.parse(inspect.getsource(handle_command)).body[0]
    assert len([n for n in ast.walk(fn) if isinstance(n, ast.If)]) <= 1
    assert "COMMANDS" in inspect.getsource(handle_command)


def test_struct_registry_drives_dispatch_and_help(monkeypatch):
    monkeypatch.setitem(mod.COMMANDS, "aria", lambda arg: f"ARIA: {arg}")
    assert handle_command("aria", "E") == "ARIA: E"
    assert handle_command("help") == "利用可能: aria, echo, help, mmse, ping, upper, wol"
