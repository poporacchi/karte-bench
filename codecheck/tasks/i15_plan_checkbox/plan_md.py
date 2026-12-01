"""plan.md のチェックボックス操作。"""


def parse_plan(md: str) -> list[dict]:
    """"- [ ] text" / "* [x] text" 形式のタスク行を {text, done, indent, line} のリストで返す。"""
    raise NotImplementedError


def toggle_task(md: str, text: str) -> str:
    """text と一致する最初のタスクの完了状態を反転した Markdown を返す。見つからなければ ValueError。"""
    raise NotImplementedError


def progress(md: str) -> tuple[int, int]:
    """(完了数, 総数) を返す。"""
    raise NotImplementedError
