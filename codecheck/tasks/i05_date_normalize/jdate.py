"""日本語日付表記の正規化。"""


def normalize_date(s):
    """和暦/西暦、全角/半角、曜日付きの日付文字列を "YYYY-MM-DD" に正規化する。

    解釈できない・存在しない日付・曜日不一致の場合は None。
    """
    raise NotImplementedError
