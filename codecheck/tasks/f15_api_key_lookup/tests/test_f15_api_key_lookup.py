import sys; sys.path.insert(0, ".")
import pytest
from api_key import get_api_key


def test_env_first():
    assert get_api_key({"ANTHROPIC_API_KEY": " sk-env "}, lambda s: "sk-kc", "/nonexistent") == "sk-env"


def test_empty_env_falls_through():
    assert get_api_key({"ANTHROPIC_API_KEY": ""}, lambda s: "sk-kc\n", "/nonexistent") == "sk-kc"
    assert get_api_key({"ANTHROPIC_API_KEY": "   "}, lambda s: "sk-kc", "/nonexistent") == "sk-kc"


def test_keychain_none_then_file(tmp_path):
    f = tmp_path / "key.txt"
    f.write_text("\n\n  sk-file  \nsecond\n", encoding="utf-8")
    assert get_api_key({}, lambda s: None, str(f)) == "sk-file"


def test_keychain_empty_then_file(tmp_path):
    f = tmp_path / "key.txt"
    f.write_text("sk-file\n", encoding="utf-8")
    assert get_api_key({}, lambda s: "", str(f)) == "sk-file"


def test_missing_file_raises_lookup():
    with pytest.raises(LookupError):
        get_api_key({}, lambda s: None, "/nonexistent/key.txt")


def test_empty_file_raises_lookup(tmp_path):
    f = tmp_path / "key.txt"
    f.write_text("\n  \n", encoding="utf-8")
    with pytest.raises(LookupError):
        get_api_key({}, lambda s: None, str(f))
