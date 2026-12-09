"""video-scripts/batch*.md の台本を episodes/*.json に変換する。

使い方:
    python md_to_episodes.py            # 全話（手作りの 01-tokyo.json は上書きしない）
"""
import json
import re
from pathlib import Path

ROOT = Path(__file__).parent
SCRIPTS = ROOT.parent / "video-scripts"
WRAP = 11  # テロップ1行の最大文字数

ROMAJI = {
    "北海道": "hokkaido", "青森県": "aomori", "岩手県": "iwate", "宮城県": "miyagi", "秋田県": "akita",
    "山形県": "yamagata", "福島県": "fukushima", "茨城県": "ibaraki", "栃木県": "tochigi", "群馬県": "gunma",
    "埼玉県": "saitama", "千葉県": "chiba", "東京都": "tokyo", "神奈川県": "kanagawa", "新潟県": "niigata",
    "富山県": "toyama", "石川県": "ishikawa", "福井県": "fukui", "山梨県": "yamanashi", "長野県": "nagano",
    "岐阜県": "gifu", "静岡県": "shizuoka", "愛知県": "aichi", "三重県": "mie", "滋賀県": "shiga",
    "京都府": "kyoto", "大阪府": "osaka", "兵庫県": "hyogo", "奈良県": "nara", "和歌山県": "wakayama",
    "鳥取県": "tottori", "島根県": "shimane", "岡山県": "okayama", "広島県": "hiroshima", "山口県": "yamaguchi",
    "徳島県": "tokushima", "香川県": "kagawa", "愛媛県": "ehime", "高知県": "kochi", "福岡県": "fukuoka",
    "佐賀県": "saga", "長崎県": "nagasaki", "熊本県": "kumamoto", "大分県": "oita", "宮崎県": "miyazaki",
    "鹿児島県": "kagoshima", "沖縄県": "okinawa",
}

# 読み上げで間違えやすい表記の置きかえ（読み上げ用の文だけに使う）
READINGS = [
    ("D'グラフォート", "ディーグラフォート"),
    ("タワー111", "タワーワンワンワン"),
    (" vs ", "たい"),
    (" → ", "、"),
    ("→", "、"),
    ("＝", "イコール"),
]


BREAK_AFTER = set("、。！？…） はがでをにともへや")
LONG = 30  # これより長い文は「、」で分けて別のテロップにする
SLACK = 4  # 区切れない語はこの文字数まではみ出してよい（「ありがと/う」のような泣き別れを防ぐ）


def wrap(text, width=WRAP):
    """助詞や句読点の後ろで区切り、1行 width 文字以内に折り返す（数字の途中では切らない）。"""
    text = text.replace("「", "").replace("」", "")
    units, cur = [], ""
    for i, ch in enumerate(text):
        nxt = text[i + 1:i + 2]
        if ch in "、。！？…" and not cur and units:
            units[-1] += ch  # 句読点は前の語にくっつける
            continue
        if ch == "（" and cur:
            units.append(cur)
            cur = ""
        cur += ch
        if ch == "で" and nxt in ("す", "し"):
            continue  # 「です」「でした」は切らない
        if ch in BREAK_AFTER:
            units.append(cur)
            cur = ""
    if cur:
        units.append(cur)
    lines, line = [], ""
    for unit in units:
        if len(line) + len(unit) > width and line:
            lines.append(line)
            line = ""
        while len(unit) > width + SLACK:
            lines.append(unit[:width])
            unit = unit[width:]
        line += unit
    if line:
        lines.append(line)
    merged = []
    for l in lines:
        if merged and len(l.strip()) <= 2:
            merged[-1] += l  # 2文字以下の行は前の行に戻す
        else:
            merged.append(l)
    merged = [l.strip().rstrip("、。") for l in merged]
    return "\n".join(l for l in merged if l)


def sentences(line):
    """1行を文ごとに分け、長すぎる文は「、」でさらに分ける。"""
    out = []
    for s in re.findall(r"[^。！？]+[。！？]*", line):
        s = s.strip()
        if len(s) <= LONG:
            out.append(s)
            continue
        parts = re.findall(r"[^、]+、?", s)
        cur = ""
        for p in parts:
            if cur and len(cur) + len(p) > LONG:
                out.append(cur)
                cur = ""
            cur += p
        out.append(cur)
    return [s for s in out if s]


def price_telop(price):
    m = re.match(r"(\d+億)(.*)", price)
    return f"{m.group(1)}\n{m.group(2)}" if m and m.group(2) else price


def to_say(line):
    for a, b in READINGS:
        line = line.replace(a, b)
    return line


def parse_episode(block):
    head = block.splitlines()[0]
    m = re.match(r"#(\d+) (\S+?)：(.+)", head)
    number, pref, name = int(m.group(1)), m.group(2), re.sub(r"（.*?）$", "", m.group(3)).strip()
    price = re.search(r"- 価格：(\S+)", block).group(1)

    segments = []
    for part in re.finditer(r"\*\*(.+?)\*\*\n(.*?)(?=\n\*\*|\n---|\Z)", block, re.S):
        title, body = part.group(1), part.group(2)
        for line in (l.strip() for l in body.splitlines()):
            if not line or line.startswith("（"):
                continue
            if title == "価格発表":
                segments.append({"say": to_say(line), "telop": price_telop(price), "style": "price"})
            elif title == "物件紹介":
                shown = name if len(name) <= 16 else wrap(name, 10)
                segments.append({"say": to_say(line), "telop": pref + "\n" + shown})
            else:
                for s in sentences(line):
                    segments.append({"say": to_say(s), "telop": wrap(s)})

    return {
        "id": f"{number:02d}-{ROMAJI[pref]}",
        "number": number,
        "prefecture": pref,
        "speaker": 3,
        "speed": 1.15,
        "segments": segments,
    }


def main():
    out_dir = ROOT / "episodes"
    count = 0
    for md in sorted(SCRIPTS.glob("batch*.md")):
        text = md.read_text(encoding="utf-8").replace("\r\n", "\n")
        for block in text.split("\n## ")[1:]:
            if not block.startswith("#"):
                continue
            ep = parse_episode(block)
            path = out_dir / f"{ep['id']}.json"
            if ep["id"] == "01-tokyo":
                continue  # 手作りのデータを残す
            path.write_text(json.dumps(ep, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
            count += 1
    print(f"{count} 話を書き出しました")


if __name__ == "__main__":
    main()
