#!/usr/bin/env python3
"""README とサイト（docs/）に、Zenn の最新記事と統計を書き込む。

GitHub Actions が毎日実行する（.github/workflows/update-profile.yml）。
手元で試すとき:
    GITHUB_TOKEN=$(gh auth token) python scripts/update_profile.py

書き換えるのは、次の目印で挟まれた部分だけ:
    <!-- ZENN:START --> ... <!-- ZENN:END -->              最新記事
    <!-- WORKS:START --> ... <!-- WORKS:END -->            作品カードの並び（README のみ）
    <!-- STACK:START --> ... <!-- STACK:END -->            技術スタックの画像と代替テキスト（README のみ）
    <!-- ZENN-COUNT:START -->33<!-- ZENN-COUNT:END -->    記事数
    <!-- STATS:START --> ... <!-- STATS:END -->            統計（サイトのみ）
    <!-- UPDATED:START -->...<!-- UPDATED:END -->         更新日
README の画像 docs/assets/readme/*.svg（ターミナル風のプロフィール・スタック・作品カード）は
毎回まるごと作り直す。文言は scripts/profile_content.py、描き方は scripts/svg_cards.py にある。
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

import svg_cards
from profile_content import ASCII_LOGO, PROFILE, STACK, WORKS

ZENN_USER = "cvl"
GITHUB_USER = "rniakkua35"
EXCLUDE_REPOS = {GITHUB_USER}  # このリポジトリ自体は言語の集計に入れない
EXCLUDE_LANGS = {"Dockerfile", "Makefile", "Procfile"}  # 言語というより設定ファイルなので外す

README_LATEST = 5
SITE_LATEST = 6

ROOT = Path(__file__).resolve().parent.parent
README = ROOT / "README.md"
SITE = ROOT / "docs" / "index.html"
ASSETS = ROOT / "docs" / "assets" / "readme"

JST = dt.timezone(dt.timedelta(hours=9))

# 言語の色。暗い背景 #0b1220 の上で、色覚の違いがあっても見分けられる組み合わせ
# （dataviz の validate_palette.js で全ペア検証済み）。色は言語に固定し、順位では変えない。
SLOT_COLORS = ["#0ea5e9", "#8b5cf6", "#d97706", "#db2777"]
PREFERRED = {"Python": 0, "HTML": 1, "JavaScript": 2, "CSS": 3}
OTHER_COLOR = "#64748b"
MAX_LANGS = 4  # 5つ目以降は「Other」にまとめる
SHORT_LANG = {"JavaScript": "JS", "TypeScript": "TS"}  # ターミナル画像で横幅を詰めるための略称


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


def fetch_github(token: str | None) -> tuple[int, dict[str, float], dt.date]:
    """公開リポジトリの数、言語ごとの重み（リポジトリ1つ＝1として、その中の割合で配分）、アカウントの作成日を返す。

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
    user = get_json(f"https://api.github.com/users/{GITHUB_USER}", token)
    return len(repos), weights, jst_date(user["created_at"].replace("Z", "+00:00"))


# ---------------------------------------------------------------- render

def jst_date(iso: str) -> dt.date:
    return dt.datetime.fromisoformat(iso).astimezone(JST).date()


def article_url(a: dict) -> str:
    return "https://zenn.dev" + a["path"]


def render_readme_list(articles: list[dict]) -> str:
    lines = []
    for a in articles[:README_LATEST]:
        title = a["title"].replace("[", "\\[").replace("]", "\\]")
        lines.append(f"- <samp>{jst_date(a['published_at']):%Y-%m-%d}</samp>&nbsp; {a['emoji']} [{title}]({article_url(a)})")
    return "\n".join(lines)


def picture(name: str, alt: str, width: str, href: str | None = None) -> str:
    """ダーク・ライトを GitHub の表示モードで切り替える画像。"""
    base = "docs/assets/readme"
    pic = (f'<picture><source media="(prefers-color-scheme: dark)" srcset="{base}/{name}-dark.svg">'
           f'<source media="(prefers-color-scheme: light)" srcset="{base}/{name}-light.svg">'
           f'<img src="{base}/{name}-dark.svg" width="{width}" alt="{html.escape(alt)}"></picture>')
    return f'<a href="{html.escape(href)}">{pic}</a>' if href else pic


def render_readme_works() -> str:
    """横長のカード（featured）を先に1枚ずつ、残りは2列に並べる。"""
    featured = [w for w in WORKS if w.get("featured")]
    others = [w for w in WORKS if not w.get("featured")]
    alt = lambda w: f'{w["name"]}（{w["kind"]}）: {w["desc"]}'
    blocks = [picture(f'work-{w["slug"]}', alt(w), "100%", w["url"]) for w in featured]
    if others:
        blocks.append("\n".join(picture(f'work-{w["slug"]}', alt(w), "49%", w["url"]) for w in others))
    return "\n\n".join(blocks)


def render_readme_stack() -> str:
    alt = "技術スタック。" + " / ".join(f"{name}: {'・'.join(items)}" for name, items in STACK)
    return picture("stack", alt, "100%")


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


def uptime(since: dt.date, today: dt.date) -> str:
    months = (today.year - since.year) * 12 + today.month - since.month - (today.day < since.day)
    years, months = divmod(max(months, 0), 12)
    unit = lambda n, w: f"{n} {w}" + ("s" if n != 1 else "")
    return ", ".join(p for p in (unit(years, "year") if years else "", unit(months, "month")) if p)


def short_title(title: str) -> str:
    """「本題 ― 副題」の形なら本題だけにする。"""
    return re.split(r"\s[―—]\s", title)[0].strip()


def render_readme_svgs(articles: list[dict], repo_count: int, segs: list[tuple[str, float, str]],
                       since: dt.date, today: dt.date) -> dict[Path, str]:
    recent = sum(1 for a in articles if (today - jst_date(a["published_at"])).days < 30)
    rows = [(k, uptime(since, today) if v is None else v) for k, v in PROFILE]
    stats = [
        ("Zenn", f"{len(articles)} articles · {recent} in 30 days"),
        ("Repos", f"{repo_count} public"),
    ]
    latest = None
    last_login = "Last login: (none)"
    if articles:
        a = articles[0]
        latest = (f"{jst_date(a['published_at']):%m/%d}", short_title(a["title"]))
        # sshd の表示の形。日時は Zenn に最後に投稿した日時（日が1桁なら空白で詰める）
        d = dt.datetime.fromisoformat(a["published_at"]).astimezone(JST)
        last_login = f"Last login: {d:%a %b} {d.day:>2} {d:%H:%M:%S %Y} from zenn.dev".replace("  ", " \u00a0")
    langs = [(SHORT_LANG.get(n, n), p, c) for n, p, c in segs]

    out: dict[Path, str] = {}
    for theme in svg_cards.THEMES:
        sfx = theme.name
        out[ASSETS / f"terminal-{sfx}.svg"] = svg_cards.render_terminal(theme, ASCII_LOGO, rows, stats, latest, langs, last_login)
        out[ASSETS / f"stack-{sfx}.svg"] = svg_cards.render_stack(theme, STACK)
        for work in WORKS:
            out[ASSETS / f"work-{work['slug']}-{sfx}.svg"] = svg_cards.render_work(theme, work)
    return out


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
    repo_count, weights, since = fetch_github(token)
    count = str(len(articles))
    tiles = stat_tiles(articles, repo_count, today)
    segs = language_segments(weights)

    readme = README.read_text(encoding="utf-8")
    readme = replace_block(readme, "ZENN", render_readme_list(articles))
    readme = replace_block(readme, "ZENN-COUNT", count, inline=True)
    readme = replace_block(readme, "WORKS", render_readme_works())
    readme = replace_block(readme, "STACK", render_readme_stack())

    site = SITE.read_text(encoding="utf-8")
    site = replace_block(site, "ZENN", render_site_cards(articles))
    site = replace_block(site, "ZENN-COUNT", count, inline=True)
    site = replace_block(site, "STATS", render_stats_html(tiles, segs))

    outputs = {README: readme, SITE: site, **render_readme_svgs(articles, repo_count, segs, since, today)}

    # 中身が変わったときだけ更新日を書き換える（日付だけの差分で毎日コミットしないため）
    def current(path: Path) -> str | None:
        return path.read_text(encoding="utf-8") if path.exists() else None

    if all(current(path) == content for path, content in outputs.items()):
        print("変更なし")
        return

    outputs[SITE] = replace_block(site, "UPDATED", f"{today:%Y-%m-%d}", inline=True)
    ASSETS.mkdir(parents=True, exist_ok=True)
    for path, content in outputs.items():
        if write_if_changed(path, content):
            print(f"更新: {path.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
