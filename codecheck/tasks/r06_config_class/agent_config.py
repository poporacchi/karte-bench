"""エージェント設定の読み込み。"""

_CONFIG: dict[str, str] = {}


def load_config(text: str) -> None:
    """key=value テキストを読み込んで設定を置き換える。"""
    _CONFIG.clear()
    for line in text.splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        if "=" not in line:
            continue
        k, v = line.split("=", 1)
        _CONFIG[k.strip()] = v.strip()


def get(key: str, default=None):
    return _CONFIG.get(key, default)


def require(key: str) -> str:
    if key not in _CONFIG:
        raise KeyError(f"設定 {key} がありません")
    return _CONFIG[key]
