import sys; sys.path.insert(0, ".")
import pytest
from kvconfig import parse_config


def test_basic_and_comments():
    text = """
# コメント
; これもコメント
MODEL = gemma4:27b
  PORT=8080
export DOCS_DIR=/srv/rag/docs
"""
    assert parse_config(text) == {"MODEL": "gemma4:27b", "PORT": "8080", "DOCS_DIR": "/srv/rag/docs"}


def test_quotes_keep_hash_and_spaces():
    text = 'TITLE="RAG bot # v2"\nNOTE=\'  spaced  \'\nRAW= a "b" c '
    cfg = parse_config(text)
    assert cfg["TITLE"] == "RAG bot # v2"
    assert cfg["NOTE"] == "  spaced  "
    assert cfg["RAW"] == 'a "b" c'


def test_equals_in_value():
    assert parse_config("URL=http://x/?a=1&b=2")["URL"] == "http://x/?a=1&b=2"


def test_env_substitution():
    cfg = parse_config("KEY=${API_KEY}\nPATH2=${HOME}/rag\nMISSING=${NOPE}x", env={"API_KEY": "sk-1", "HOME": "/Users/k"})
    assert cfg == {"KEY": "sk-1", "PATH2": "/Users/k/rag", "MISSING": "x"}


def test_env_none_and_os_environ_not_used(monkeypatch):
    monkeypatch.setenv("SHOULD_NOT_LEAK", "leak")
    assert parse_config("A=${SHOULD_NOT_LEAK}") == {"A": ""}


def test_duplicate_last_wins():
    assert parse_config("A=1\nA=2") == {"A": "2"}


def test_empty():
    assert parse_config("") == {}
    assert parse_config("\n# only\n") == {}


def test_errors_with_line_number():
    with pytest.raises(ValueError, match="3"):
        parse_config("A=1\n\nBROKEN LINE\n")
    with pytest.raises(ValueError, match="1"):
        parse_config("=value")
