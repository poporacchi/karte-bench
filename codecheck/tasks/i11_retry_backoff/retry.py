"""指数バックオフ付きリトライ。"""
import time


def retry(fn, *, attempts: int = 3, base: float = 0.5, factor: float = 2.0,
          max_delay=None, retry_on=(Exception,), sleep=time.sleep):
    """fn() を最大 attempts 回試行する。失敗ごとに base*factor**i 秒 sleep する。

    retry_on 以外の例外は即送出。attempts 回失敗で最後の例外を送出。
    """
    raise NotImplementedError
