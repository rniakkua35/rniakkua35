#!/usr/bin/env python3
"""README とサイト（docs/）に、Zenn の最新記事と統計を書き込む。

GitHub Actions が毎日実行する（.github/workflows/update-profile.yml）。
手元で試すとき:
    GITHUB_TOKEN=$(gh auth token) python scripts/update_profile.py

書き換えるのは、次の目印で挟まれた部分だけ:
    <!-- ZENN:START --> ... <!-- ZENN:END -->              最新記事
    <!-- ZENN-COUNT:START -->33<!-- ZENN-COUNT:END -->    記事数
    <!-- STATS:START --> ... <!-- STATS:END -->            統計（サイトのみ）
    <!-- UPDATED:START -->...<!-- UPDATED:END -->         更新日
統計カード docs/assets/stats.svg は毎回まるごと作り直す。
標準ライブラリだけで動く。
"""

from __future__ import annotations

import datetime as dt
import html
import json
import os
import re
import sys
import urllib.request
from pathlib import Path

ZENN_USER = "cvl"
GITHUB_USER = "rniakkua35"
EXCLUDE_REPOS = {GITHUB_USER}  # このリポジトリ自体は言語の集計に入れない
EXCLUDE_LANGS = {"Dockerfile", "Makefile", "Procfile"}  # 言語というより設定ファイルなので外す

README_LATEST = 5
SITE_LATEST = 6

ROOT = Path(__file__).resolve().parent.parent
README = ROOT / "README.md"
SITE = ROOT / "docs" / "index.html"
STATS_SVG = ROOT / "docs" / "assets" / "stats.svg"

JST = dt.timezone(dt.timedelta(hours=9))

# 言語の色。暗い背景 #0b1220 の上で、色覚の違いがあっても見分けられる組み合わせ
# （dataviz の validate_palette.js で全ペア検証済み）。色は言語に固定し、順位では変えない。
SLOT_COLORS = ["#0ea5e9", "#8b5cf6", "#d97706", "#db2777"]
PREFERRED = {"Python": 0, "HTML": 1, "JavaScript": 2, "CSS": 3}
OTHER_COLOR = "#64748b"
MAX_LANGS = 4  # 5つ目以降は「Other」にまとめる


# ---------------------------------------------------------------- fetch

def get_json(url: str, token: str | None = None):
    req = urllib.request.Request(url, headers={
        "User-Agent": "profile-updater",
        "Accept": "application/json",
    })
    if token:
        req.add_header("Authorization", f"Bearer {token}")
    with urllib.request.urlopen(req, timeout=30) as res:
        return json.load(res)


def fetch_zenn_articles() -> list[dict]:
    articles, page = [], 1
    while page:
        data = get_json(f"https://zenn.dev/api/articles?username={ZENN_USER}&order=latest&page={page}")
        articles += data.get("articles", [])
        page = data.get("next_page")
    articles.sort(key=lambda a: a["published_at"], reverse=True)
    return articles


def fetch_github(token: str | None) -> tuple[int, dict[str, float]]:
    """公開リポジトリの数と、言語ごとの重み（リポジトリ1つ＝1として、その中の割合で配分）を返す。

    バイト数をそのまま足すと、巨大な HTML を含むリポジトリ1つで割合が埋まってしまうため、
    リポジトリごとに割合へ直してから足している。
    """
    repos = get_json(f"https://api.github.com/users/{GITHUB_USER}/repos?per_page=100&type=owner", token)
    repos = [r for r in repos
             if not r["fork"] and not r["archived"] and not r["private"] and r["name"] not in EXCLUDE_REPOS]
    weights: dict[str, float] = {}
    for repo in repos:
        langs = get_json(repo["languages_url"], token)
        langs = {k: v for k, v in langs.items() if k not in EXCLUDE_LANGS}
        total = sum(langs.values())
        if not total:
            continue
        for name, size in langs.items():
            weights[name] = weights.get(name, 0.0) + size / total
    return len(repos), weights


# ---------------------------------------------------------------- render

def jst_date(iso: str) -> dt.date:
    return dt.datetime.fromisoformat(iso).astimezone(JST).date()


def article_url(a: dict) -> str:
    return "https://zenn.dev" + a["path"]


def render_readme_list(articles: list[dict]) -> str:
    lines = []
    for a in articles[:README_LATEST]:
        title = a["title"].replace("[", "\\[").replace("]", "\\]")
        lines.append(f"- {a['emoji']} [{title}]({article_url(a)}) <sub>{jst_date(a['published_at']):%Y-%m-%d}</sub>")
    return "\n".join(lines)


def render_site_cards(articles: list[dict]) -> str:
    cards = []
    for a in articles[:SITE_LATEST]:
        d = jst_date(a["published_at"])
        cards.append(
            f'          <a class="post" href="{html.escape(article_url(a))}">\n'
            f'            <span class="post-emoji" aria-hidden="true">{html.escape(a["emoji"])}</span>\n'
            f'            <span class="post-body">\n'
            f'              <span class="post-title">{html.escape(a["title"])}</span>\n'
            f'              <span class="post-meta"><time datetime="{d:%Y-%m-%d}">{d:%Y.%m.%d}</time></span>\n'
            f'            </span>\n'
            f'          </a>'
        )
    return "\n".join(cards)


def language_segments(weights: dict[str, float]) -> list[tuple[str, float, str]]:
    """(名前, 割合, 色) のリスト。上位 MAX_LANGS 個に色を割り当て、残りは Other。"""
    total = sum(weights.values()) or 1.0
    ranked = sorted(weights.items(), key=lambda kv: kv[1], reverse=True)
    top, rest = ranked[:MAX_LANGS], ranked[MAX_LANGS:]

    used = {PREFERRED[n] for n, _ in top if n in PREFERRED}
    free = [i for i in range(len(SLOT_COLORS)) if i not in used]
    segments = []
    for name, w in top:
        slot = PREFERRED[name] if name in PREFERRED else free.pop(0)
        segments.append((name, w / total, SLOT_COLORS[slot]))
    other = sum(w for _, w in rest)
    if other > 0:
        segments.append(("Other", other / total, OTHER_COLOR))
    return segments


def stat_tiles(articles: list[dict], repo_count: int, today: dt.date) -> list[tuple[str, str]]:
    """(値, ラベル) のリスト。README の SVG とサイトの HTML で同じものを使う。"""
    recent = sum(1 for a in articles if (today - jst_date(a["published_at"])).days < 30)
    last = jst_date(articles[0]["published_at"]) if articles else None
    return [
        (str(len(articles)), "Zenn の記事"),
        (str(recent), "直近30日の記事"),
        (f"{last:%m/%d}" if last else "—", "最終投稿"),
        (str(repo_count), "公開リポジトリ"),
    ]


def langs_summary(segs: list[tuple[str, float, str]]) -> str:
    return "、".join(f"{n} {p:.0%}" for n, p, _ in segs)


def render_stats_html(tiles: list[tuple[str, str]], segs: list[tuple[str, float, str]]) -> str:
    """サイト用。画像だとスマホで文字が小さくなるので、HTML で描いて CSS で並びを変える。"""
    i = " " * 10
    out = [f'{i}<div class="stat-tiles">']
    for value, label in tiles:
        out.append(f'{i}  <div class="stat"><span class="stat-value">{html.escape(value)}</span>'
                   f'<span class="stat-label">{html.escape(label)}</span></div>')
    out.append(f'{i}</div>')
    out.append(f'{i}<p class="langs-title">公開リポジトリの言語</p>')
    out.append(f'{i}<div class="lang-bar" role="img" aria-label="{html.escape(langs_summary(segs))}">')
    for name, share, color in segs:
        out.append(f'{i}  <span style="flex-grow:{share * 1000:.0f};background:{color}" '
                   f'title="{html.escape(name)} {share:.0%}"></span>')
    out.append(f'{i}</div>')
    out.append(f'{i}<ul class="lang-legend">')
    for name, share, color in segs:
        out.append(f'{i}  <li><i style="background:{color}" aria-hidden="true"></i>{html.escape(name)} <b>{share:.0%}</b></li>')
    out.append(f'{i}</ul>')
    return "\n".join(out)


def render_stats_svg(tiles: list[tuple[str, str]], segs: list[tuple[str, float, str]], today: dt.date) -> str:
    W, H, PAD = 800, 248, 32
    tile_w, tile_gap, tile_y, tile_h = 172, 16, 64, 88
    sans = "'Segoe UI', 'Hiragino Sans', 'Noto Sans JP', 'Helvetica Neue', Arial, sans-serif"
    mono = "'JetBrains Mono', 'SFMono-Regular', Consolas, monospace"

    out = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" '
        f'aria-labelledby="stats-title stats-desc">',
        '  <title id="stats-title">cvl の統計</title>',
    ]
    desc = "、".join(f"{label} {value}" for value, label in tiles)
    desc += "。公開リポジトリの言語: " + langs_summary(segs)
    out.append(f'  <desc id="stats-desc">{html.escape(desc)}</desc>')
    out.append(f'  <rect x="0.5" y="0.5" width="{W - 1}" height="{H - 1}" rx="16" fill="#0b1220" stroke="#1e2a44"/>')
    out.append(f'  <text x="{PAD}" y="40" font-family="{mono}" font-size="13" letter-spacing="1" fill="#22d3ee">~/stats</text>')
    out.append(f'  <text x="{W - PAD}" y="40" text-anchor="end" font-family="{mono}" font-size="12" fill="#64748b">'
               f'updated {today:%Y-%m-%d}</text>')

    for i, (value, label) in enumerate(tiles):
        x = PAD + i * (tile_w + tile_gap)
        out.append(f'  <rect x="{x}" y="{tile_y}" width="{tile_w}" height="{tile_h}" rx="12" fill="#111c33" stroke="#1e2a44"/>')
        out.append(f'  <text x="{x + 20}" y="{tile_y + 46}" font-family="{sans}" font-size="32" font-weight="600" '
                   f'fill="#e2e8f0">{html.escape(value)}</text>')
        out.append(f'  <text x="{x + 20}" y="{tile_y + 72}" font-family="{sans}" font-size="13" fill="#94a3b8">'
                   f'{html.escape(label)}</text>')

    # 言語の割合：細い分割バー（8px・両端丸め・区切りは背景色の2pxすき間）＋凡例に名前と割合
    bar_x, bar_y, bar_w, bar_h, gap = PAD, 190, W - PAD * 2, 8, 2
    out.append(f'  <text x="{PAD}" y="{bar_y - 12}" font-family="{sans}" font-size="13" fill="#94a3b8">公開リポジトリの言語</text>')
    out.append(f'  <clipPath id="bar"><rect x="{bar_x}" y="{bar_y}" width="{bar_w}" height="{bar_h}" rx="{bar_h / 2}"/></clipPath>')
    out.append('  <g clip-path="url(#bar)">')
    usable = bar_w - gap * (len(segs) - 1)
    cx = bar_x
    for name, share, color in segs:
        w = usable * share
        out.append(f'    <rect x="{cx:.1f}" y="{bar_y}" width="{w:.1f}" height="{bar_h}" fill="{color}">'
                   f'<title>{html.escape(name)} {share:.0%}</title></rect>')
        cx += w + gap
    out.append('  </g>')

    lx = PAD
    for name, share, color in segs:
        label = f"{name} {share:.0%}"
        out.append(f'  <circle cx="{lx + 5}" cy="{bar_y + 30}" r="5" fill="{color}"/>')
        out.append(f'  <text x="{lx + 16}" y="{bar_y + 35}" font-family="{mono}" font-size="12.5" fill="#cbd5e1">'
                   f'{html.escape(label)}</text>')
        lx += 16 + int(len(label) * 7.8) + 24
    out.append('</svg>')
    return "\n".join(out) + "\n"


# ---------------------------------------------------------------- write

def replace_block(text: str, name: str, body: str, inline: bool = False) -> str:
    start, end = f"<!-- {name}:START -->", f"<!-- {name}:END -->"
    pattern = re.compile(re.escape(start) + r".*?" + re.escape(end), re.S)
    if not pattern.search(text):
        return text
    inner = body if inline else f"\n{body}\n"
    return pattern.sub(lambda _: f"{start}{inner}{end}", text)


def write_if_changed(path: Path, content: str) -> bool:
    old = path.read_text(encoding="utf-8") if path.exists() else None
    if old == content:
        return False
    path.write_text(content, encoding="utf-8", newline="\n")
    return True


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    token = os.environ.get("GITHUB_TOKEN") or None
    today = dt.datetime.now(JST).date()

    articles = fetch_zenn_articles()
    if not articles:
        raise SystemExit("Zenn の記事が取得できませんでした。書き換えずに終了します。")
    repo_count, weights = fetch_github(token)
    count = str(len(articles))
    tiles = stat_tiles(articles, repo_count, today)
    segs = language_segments(weights)

    readme = README.read_text(encoding="utf-8")
    readme = replace_block(readme, "ZENN", render_readme_list(articles))
    readme = replace_block(readme, "ZENN-COUNT", count, inline=True)

    site = SITE.read_text(encoding="utf-8")
    site = replace_block(site, "ZENN", render_site_cards(articles))
    site = replace_block(site, "ZENN-COUNT", count, inline=True)
    site = replace_block(site, "STATS", render_stats_html(tiles, segs))

    stats = render_stats_svg(tiles, segs, today)

    # 中身が変わったときだけ更新日を書き換える（日付だけの差分で毎日コミットしないため）
    content_changed = (
        readme != README.read_text(encoding="utf-8")
        or site != SITE.read_text(encoding="utf-8")
        or re.sub(r"updated \d{4}-\d{2}-\d{2}", "", stats)
        != re.sub(r"updated \d{4}-\d{2}-\d{2}", "", STATS_SVG.read_text(encoding="utf-8") if STATS_SVG.exists() else "")
    )
    if not content_changed:
        print("変更なし")
        return

    site = replace_block(site, "UPDATED", f"{today:%Y-%m-%d}", inline=True)
    for path, content in ((README, readme), (SITE, site), (STATS_SVG, stats)):
        if write_if_changed(path, content):
            print(f"更新: {path.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
