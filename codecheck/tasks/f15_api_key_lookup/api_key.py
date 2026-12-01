"""Anthropic API キーの探索。"""
import os


def get_api_key(env: dict, keychain_lookup, key_file: str) -> str:
    """環境変数 → キーチェーン → ファイル の順に API キーを探す。"""
    key = env.get("ANTHROPIC_API_KEY")
    if key is not None:
        return key
    key = keychain_lookup("anthropic")
    if key is not None:
        return key
    with open(key_file, encoding="utf-8") as f:
        key = f.readline().strip()
    if key:
        return key
    raise LookupError("API キーが見つかりません")
