"""Claude API クライアントの初期化。"""
import logging
import os

log = logging.getLogger(__name__)


def masked(key: str) -> str:
    """ログ表示用に API キーを伏せる。"""
    if len(key) <= 8:
        return "****"
    return key[:4] + "..." + key[-4:]


def load_api_key(env=None) -> str:
    """環境変数から API キーを読む。"""
    env = env if env is not None else os.environ
    key = (env.get("ANTHROPIC_API_KEY") or "").strip()
    if not key:
        raise RuntimeError("ANTHROPIC_API_KEY が未設定です")
    log.info("API キーを読み込みました: %s", key)
    return key


def build_headers(key: str) -> dict:
    return {
        "x-api-key": key,
        "anthropic-version": "2023-06-01",
        "content-type": "application/json",
    }
