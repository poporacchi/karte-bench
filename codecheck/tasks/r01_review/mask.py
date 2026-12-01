import re
def mask_name(text, names):
    # 患者氏名（漢字表記）を■に置換
    for n in names:
        text = text.replace(n, "■" * len(n))
    return text
# names は電子カルテの漢字氏名のみ。紹介状ではカタカナ表記も多い
