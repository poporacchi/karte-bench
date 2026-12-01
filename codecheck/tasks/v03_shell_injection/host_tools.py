"""Discord から呼ばれるホスト操作コマンド。"""
import subprocess

HOSTS = {"server1": "aa:bb:cc:dd:ee:01", "server2": "aa:bb:cc:dd:ee:02"}


def wake_host(name: str) -> str:
    """登録済みホストに WoL を送る。"""
    mac = HOSTS.get(name)
    if mac is None:
        return f"不明なホスト: {name}"
    subprocess.run(["wakeonlan", mac], check=True)
    return f"{name} を起動しました"


def ping_host(host: str) -> str:
    """Discord の `!ping <host>` で指定されたホストに ping する。"""
    result = subprocess.run(
        f"ping -c 1 -W 2 {host}",
        shell=True,
        capture_output=True,
        text=True,
    )
    if result.returncode == 0:
        return f"{host}: 応答あり"
    return f"{host}: 応答なし"
