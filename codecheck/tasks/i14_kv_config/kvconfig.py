"""key=value 設定のパース。"""


def parse_config(text: str, env=None) -> dict[str, str]:
    """key=value 形式の設定テキストを dict にする。

    コメント(# ;)・空行は無視、export 接頭辞は無視、引用符は外す、${NAME} は env で置換。
    """
    raise NotImplementedError
