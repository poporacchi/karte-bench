"""Discord 送信用のメッセージ分割。"""


def chunk_message(text: str, limit: int = 2000) -> list[str]:
    """text を Discord の文字数上限 limit 以下のチャンクに分割する。

    - text が空なら [] を返す。len(text) <= limit ならそのまま [text]。
    - 分割位置は limit 以内の最後の改行の直後を優先し、改行が無ければ limit 文字で切る。
    - コードブロック(```)が開いたまま分割する場合は、チャンク末尾でフェンスを閉じ、
      次のチャンク先頭で同じ言語指定付きのフェンスを開き直す。
    """
    raise NotImplementedError
