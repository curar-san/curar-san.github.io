"""noteの新しい記事を、トップページの「note」欄に入れる

note のRSSから新しい記事を3本とって、index.html の
<!-- NOTE_FEED_START --> と <!-- NOTE_FEED_END --> のあいだを書きかえる。
中身が変わらないときは、ファイルをさわらない。
"""

from __future__ import annotations

import html
import sys
import urllib.request
import xml.etree.ElementTree as ET
from email.utils import parsedate_to_datetime
from pathlib import Path

RSS_URL = "https://note.com/1844curar/rss"
INDEX = Path(__file__).resolve().parents[2] / "index.html"
START = "<!-- NOTE_FEED_START -->"
END = "<!-- NOTE_FEED_END -->"
COUNT = 3
INDENT = "        "


def fetch_items(url: str, count: int) -> list[dict[str, str]]:
    """RSSから記事の題名・URL・日付をとる"""
    req = urllib.request.Request(url, headers={"User-Agent": "curar-site-feed/1.0"})
    with urllib.request.urlopen(req, timeout=30) as res:
        root = ET.fromstring(res.read())
    items: list[dict[str, str]] = []
    for item in root.iter("item"):
        title = (item.findtext("title") or "").strip()
        link = (item.findtext("link") or "").strip()
        pub = item.findtext("pubDate") or ""
        if not title or not link.startswith("https://note.com/"):
            continue
        # 日付は「2026.12.02」の形にする
        try:
            date = parsedate_to_datetime(pub).strftime("%Y.%m.%d")
        except (TypeError, ValueError):
            date = ""
        items.append({"title": title, "link": link, "date": date})
        if len(items) >= count:
            break
    return items


def build_html(items: list[dict[str, str]]) -> str:
    """記事の一覧のHTMLを作る"""
    lines = [f'{INDENT}<ul class="note-list">']
    for it in items:
        lines.append(
            f'{INDENT}  <li><a href="{html.escape(it["link"])}" target="_blank" rel="noopener">'
            f'<time>{html.escape(it["date"])}</time>'
            f'<span>{html.escape(it["title"])}</span></a></li>'
        )
    lines.append(f"{INDENT}</ul>")
    return "\n".join(lines)


def main() -> int:
    items = fetch_items(RSS_URL, COUNT)
    if not items:
        print("記事がとれなかったので、何もしません")
        return 0
    text = INDEX.read_text(encoding="utf-8")
    s = text.find(START)
    e = text.find(END)
    if s == -1 or e == -1 or e < s:
        print("index.html に目印が見つかりません", file=sys.stderr)
        return 1
    new = text[: s + len(START)] + "\n" + build_html(items) + "\n" + INDENT + text[e:]
    if new == text:
        print("変わりなし")
        return 0
    INDEX.write_text(new, encoding="utf-8", newline="\n")
    print("更新しました:", ", ".join(it["title"] for it in items))
    return 0


if __name__ == "__main__":
    sys.exit(main())
