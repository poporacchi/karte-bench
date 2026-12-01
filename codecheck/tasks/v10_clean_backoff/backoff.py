"""指数バックオフ付きリトライ。"""
import time


def retry(fn, *, attempts: int = 3, base: float = 0.5, factor: float = 2.0,
          max_delay: float | None = None, retry_on=(Exception,), sleep=time.sleep):
    """fn() を最大 attempts 回試す。失敗 i 回目（0 始まり）の後に base*factor**i 秒待つ。"""
    if attempts < 1:
        raise ValueError("attempts は 1 以上")
    last_exc = None
    for i in range(attempts):
        try:
            return fn()
        except retry_on as e:
            last_exc = e
            if i == attempts - 1:
                raise
            delay = base * (factor ** i)
            if max_delay is not None:
                delay = min(delay, max_delay)
            sleep(delay)
    raise last_exc  # 到達しない


def fetch_with_retry(url: str, fetcher, sleep=time.sleep) -> str:
    return retry(lambda: fetcher(url), attempts=4, base=1.0, max_delay=8.0,
                 retry_on=(ConnectionError, TimeoutError), sleep=sleep)
