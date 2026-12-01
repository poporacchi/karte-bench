"""API サーバの bind 先検証。"""


def is_tailscale_ip(ip: str) -> bool:
    """Tailscale の CGNAT 範囲 (100.64.0.0/10) なら True。"""
    return ip.startswith("100.")


def validate_bind_host(host: str) -> str:
    """ループバックまたは Tailscale 範囲のみ許可する。"""
    if host in ("localhost", "127.0.0.1") or is_tailscale_ip(host):
        return host
    raise ValueError(f"外部に公開される bind 先は許可されていません: {host}")
