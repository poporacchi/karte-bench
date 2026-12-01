"""Wake-on-LAN マジックパケット生成。"""


def parse_mac(mac: str) -> bytes:
    """MAC アドレス文字列（コロン/ハイフン/ドット区切り、区切りなし）を 6 バイトにする。

    不正な場合は ValueError。
    """
    raise NotImplementedError


def format_mac(mac: str) -> str:
    """"aa:bb:cc:dd:ee:ff" 形式（小文字）に正規化する。"""
    raise NotImplementedError


def magic_packet(mac: str) -> bytes:
    """6 バイトの 0xFF + MAC 6 バイト x16 の 102 バイトを返す。"""
    raise NotImplementedError
