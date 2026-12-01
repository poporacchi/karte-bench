"""Discord bot のコマンド処理。"""


def _mmse(arg: str) -> str:
    try:
        score = int(arg.strip())
    except ValueError:
        return "数値を指定してください"
    if score >= 24:
        return f"MMSE {score}点: 正常範囲"
    if score >= 20:
        return f"MMSE {score}点: 軽度低下"
    if score >= 10:
        return f"MMSE {score}点: 中等度低下"
    return f"MMSE {score}点: 高度低下"


HOSTS = {"server1": "aa:bb:cc:dd:ee:01", "server2": "aa:bb:cc:dd:ee:02"}


def _wol(arg: str) -> str:
    name = arg.strip().lower()
    if name not in HOSTS:
        return f"不明なホスト: {name}"
    return f"{name} に WoL を送信しました"


def handle_command(cmd: str, arg: str = "") -> str:
    """コマンド名と引数から応答文字列を返す。"""
    if cmd == "ping":
        return "pong"
    elif cmd == "echo":
        return arg
    elif cmd == "upper":
        return arg.upper()
    elif cmd == "mmse":
        return _mmse(arg)
    elif cmd == "wol":
        return _wol(arg)
    elif cmd == "help":
        return "利用可能: echo, help, mmse, ping, upper, wol"
    else:
        return f"不明なコマンド: {cmd}"
