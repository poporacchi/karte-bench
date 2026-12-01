"""音声入力メモの分割。"""


def split_memo(text: str) -> list[str]:
    """"次の患者"/"別件" で区画に分け、"改行" を改行にし、末尾の "以上" を除いて返す。

    各行は前後空白を除去し連続空白は 1 つにまとめる。空の区画・空行は捨てる。
    """
    raise NotImplementedError
