"""README に載せる、SSH（Tera Term）風の SVG を作る。

Windows のタイトルバーとメニューバーが付いた Tera Term のウィンドウに、SSH でログインした直後の端末を描く。
ダーク（黒地に白文字）・ライト（白地に黒文字）の2つのテーマを同じ関数で描き、
README では <picture> で GitHub の表示モードに合わせて切り替える。

SVG は <img> として表示されるので、外部フォントは読み込めない。端末に入っているフォントで崩れないように、
横位置は文字幅を見積もって決めている（等幅は 0.6em、全角は 1em で多めに見積もる）。
"""

from __future__ import annotations

import html
import unicodedata
from dataclasses import dataclass

MONO = ("'JetBrains Mono', 'SF Mono', SFMono-Regular, 'Cascadia Code', Consolas, "
        "'Liberation Mono', Menlo, monospace")
SANS = ("'Segoe UI', 'Hiragino Sans', 'Hiragino Kaku Gothic ProN', 'Noto Sans JP', "
        "'Yu Gothic UI', Meiryo, sans-serif")
# タイトルバーとメニューは Windows の UI フォント
UI = "'Segoe UI', 'Yu Gothic UI', 'Meiryo UI', 'Hiragino Sans', 'Noto Sans JP', sans-serif"

# ウィンドウ枠の高さ。中身の位置はこの下端から決める
TITLE_H, MENU_H, COMPACT_TOP = 32, 22, 28
WINDOW_TOP = TITLE_H + MENU_H

TERATERM_MENU = ["ファイル(F)", "編集(E)", "設定(S)", "コントロール(O)", "ウィンドウ(W)", "ヘルプ(H)"]


@dataclass(frozen=True)
class Theme:
    name: str
    # 端末の中
    bg: str
    text: str
    sub: str
    muted: str
    cyan: str
    violet: str
    line: str          # tree の枝や区切り線
    panel: str         # タグやツール一覧の地
    panel_border: str
    # ウィンドウの枠（Windows のタイトルバーとメニューバー）
    frame: str
    title_bg: str
    title_text: str
    menu_bg: str
    menu_text: str
    menu_line: str
    ctrl: str          # 最小化・最大化・閉じるの記号
    scroll: str
    ansi: tuple[str, ...]  # neofetch の最後に並べる色見本（Windows の Campbell 配色）


DARK = Theme(
    "dark",
    bg="#0c0c0c", text="#ececec", sub="#a8a8a8", muted="#6f6f6f", cyan="#22d3ee", violet="#a78bfa",
    line="#3a3a3a", panel="#161616", panel_border="#303030",
    frame="#3f3f3f", title_bg="#202020", title_text="#ffffff", menu_bg="#2b2b2b", menu_text="#e8e8e8",
    menu_line="#3a3a3a", ctrl="#d6d6d6", scroll="#5c5c5c",
    ansi=("#767676", "#e74856", "#16c60c", "#f9f1a5", "#3b78ff", "#b4009e", "#61d6d6", "#f2f2f2"),
)
LIGHT = Theme(
    "light",
    bg="#ffffff", text="#1f1f1f", sub="#555555", muted="#8c8c8c", cyan="#0e7490", violet="#6d28d9",
    line="#d0d0d0", panel="#f5f5f5", panel_border="#dadada",
    frame="#c4c4c4", title_bg="#f3f3f3", title_text="#1f1f1f", menu_bg="#fbfbfb", menu_text="#1f1f1f",
    menu_line="#e3e3e3", ctrl="#1f1f1f", scroll="#b8b8b8",
    ansi=("#cccccc", "#c50f1f", "#13a10e", "#c19c00", "#0037da", "#881798", "#3a96dd", "#0c0c0c"),
)
THEMES = (DARK, LIGHT)

# 行頭に来てはいけない文字・行末に来てはいけない文字（折り返しの禁則）
NO_START = set("、。，．・：；？！）」』】〉》ー…‥ぁぃぅぇぉっゃゅょァィゥェォッャュョ")
NO_END = set("（「『【〈《")
NARROW_AMBIGUOUS = set("·×")


def esc(s: str) -> str:
    return html.escape(s, quote=True)


# ---------------------------------------------------------------- text metrics

def char_em(ch: str, mono: bool) -> float:
    eaw = unicodedata.east_asian_width(ch)
    if eaw in ("W", "F") or (eaw == "A" and ch not in NARROW_AMBIGUOUS):
        return 1.0
    if mono:
        return 0.6
    if ch == " ":
        return 0.28
    if ch.isupper() or ch.isdigit():
        return 0.62
    return 0.54


def text_width(s: str, size: float, mono: bool = False) -> float:
    return sum(char_em(ch, mono) for ch in s) * size


def truncate(s: str, size: float, max_w: float, mono: bool = False) -> str:
    if text_width(s, size, mono) <= max_w:
        return s
    while s and text_width(s + "…", size, mono) > max_w:
        s = s[:-1]
    return s.rstrip() + "…"


def tokenize(s: str) -> list[str]:
    """折り返しの単位に分ける。英数字の語はまとめ、全角文字は1文字ずつにする。"""
    tokens: list[str] = []
    word = ""
    for ch in s:
        wide = char_em(ch, False) == 1.0
        if ch == " ":
            if word:
                tokens.append(word + " ")
                word = ""
            elif tokens:
                tokens[-1] += " "
        elif wide:
            if word:
                tokens.append(word)
                word = ""
            tokens.append(ch)
        else:
            word += ch
    if word:
        tokens.append(word)
    return tokens


def wrap(s: str, size: float, max_w: float, max_lines: int) -> list[str]:
    lines: list[str] = []
    cur = ""
    for tok in tokenize(s):
        if cur and text_width((cur + tok).rstrip(), size) > max_w and tok[0] not in NO_START:
            carry = ""
            while cur and cur[-1] in NO_END:  # 開き括弧は次の行へ送る
                carry, cur = cur[-1] + carry, cur[:-1]
            lines.append(cur.rstrip())
            cur = carry + tok.lstrip()
        else:
            cur += tok
    if cur.strip():
        lines.append(cur.rstrip())
    if len(lines) > max_lines:
        lines = lines[:max_lines]
        lines[-1] = truncate(lines[-1] + "…", size, max_w)
    return lines


# ---------------------------------------------------------------- parts

def svg_open(w: int, h: int, label: str, desc: str = "") -> list[str]:
    return [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" '
            f'role="img" aria-labelledby="t d">',
            f'  <title id="t">{esc(label)}</title>',
            f'  <desc id="d">{esc(desc or label)}</desc>']


def window(t: Theme, w: int, h: int, title: str, compact: bool = False) -> tuple[list[str], int]:
    """Tera Term のウィンドウ枠。タイトルバー（アイコン・タイトル・最小化／最大化／閉じる）と、
    compact でなければメニューバーとスクロールバーも描く。戻り値は (SVG の行, 端末の中の上端 y)。"""
    tb = COMPACT_TOP if compact else TITLE_H
    mb = 0 if compact else MENU_H
    top = tb + mb
    rx = 8
    out = [
        f'  <clipPath id="win"><rect width="{w}" height="{h}" rx="{rx}"/></clipPath>',
        '  <g clip-path="url(#win)">',
        f'    <rect width="{w}" height="{h}" fill="{t.bg}"/>',
        f'    <rect width="{w}" height="{tb}" fill="{t.title_bg}"/>',
    ]
    if mb:
        out.append(f'    <rect y="{tb}" width="{w}" height="{mb}" fill="{t.menu_bg}"/>')
    out.append(f'    <line x1="0" y1="{top - 0.5}" x2="{w}" y2="{top - 0.5}" stroke="{t.menu_line}"/>')
    out.append('  </g>')
    out.append(f'  <rect x="0.5" y="0.5" width="{w - 1}" height="{h - 1}" rx="{rx - 0.5}" fill="none" stroke="{t.frame}"/>')

    # アイコン（端末の小さな絵）とタイトル
    ix, iy = (9 if compact else 11), tb / 2 - 7
    out.append(f'  <rect x="{ix}" y="{iy}" width="14" height="14" rx="3" fill="#0c0c0c" stroke="{t.cyan}"/>')
    out.append(f'  <path d="M{ix + 3.5} {iy + 4.5} L{ix + 6.5} {iy + 7} L{ix + 3.5} {iy + 9.5} M{ix + 7.5} {iy + 10} H{ix + 10.5}" '
               f'stroke="#22d3ee" stroke-width="1.3" fill="none" stroke-linecap="round" stroke-linejoin="round"/>')
    out.append(f'  <text x="{ix + 24}" y="{tb / 2 + 4.2}" font-family="{UI}" font-size="12" '
               f'fill="{t.title_text}">{esc(title)}</text>')

    # 最小化・最大化・閉じる
    bw = 36 if compact else 46
    g = 4.5 if compact else 5
    cy = tb / 2
    for i, kind in enumerate(("min", "max", "close")):
        cx = w - bw * (3 - i) + bw / 2
        if kind == "min":
            d = f"M{cx - g} {cy + 0.5} H{cx + g}"
        elif kind == "max":
            d = f"M{cx - g} {cy - g} H{cx + g} V{cy + g} H{cx - g} Z"
        else:
            d = f"M{cx - g} {cy - g} L{cx + g} {cy + g} M{cx + g} {cy - g} L{cx - g} {cy + g}"
        out.append(f'  <path d="{d}" stroke="{t.ctrl}" stroke-width="1" fill="none"/>')

    if mb:
        # 1つの文字列にして、フォントが変わっても項目の間隔がそろうようにする
        gap = "\u00a0" * 4
        menu = gap.join(esc(item) for item in TERATERM_MENU)
        out.append(f'  <text x="10" y="{tb + mb / 2 + 4.2}" font-family="{UI}" font-size="12" '
                   f'fill="{t.menu_text}">{menu}</text>')
        # 一番下までスクロールした状態のスクロールバー
        thumb_top = top + (h - top) * 0.45
        out.append(f'  <rect x="{w - 9}" y="{thumb_top:.1f}" width="4" height="{h - 10 - thumb_top:.1f}" rx="2" fill="{t.scroll}"/>')
    return out, top


def prompt_tspans(t: Theme, cwd: str = "~") -> str:
    """RHEL / Rocky Linux の bash の既定の形 [user@host dir]$ 。"""
    return (f'<tspan fill="{t.text}">[</tspan><tspan fill="{t.cyan}">cvl@cloud</tspan> '
            f'<tspan fill="{t.violet}">{esc(cwd)}</tspan><tspan fill="{t.text}">]$</tspan>')


def prompt_chars(cwd: str = "~") -> int:
    return len(f"[cvl@cloud {cwd}]$ ")


def prompt_text(t: Theme, x: float, y: float, mono_w: float, cwd: str = "~") -> str:
    """プロンプト。textLength で幅を固定し、続くコマンドの位置がフォントでずれないようにする。"""
    n = prompt_chars(cwd) - 1  # 末尾の空白は数えない
    return (f'<text x="{x}" y="{y}" textLength="{n * mono_w:.1f}" lengthAdjust="spacing">'
            f'{prompt_tspans(t, cwd)}</text>')


def fade_in(delay: float, dur: float = 0.45) -> str:
    """t=0 から透明にしておき、delay 秒後にふわっと出す。<animate> を再生しない環境ではずっと見えたまま。"""
    total = delay + dur
    return (f'<animate attributeName="opacity" values="0;0;1" keyTimes="0;{delay / total:.3f};1" '
            f'dur="{total:.2f}s" fill="freeze"/>')


def dotted_tspans(t: Theme, value: str, color: str) -> str:
    """「A · B · C」の区切りだけを薄い色にする。"""
    parts = value.split(" · ")
    sep = f'<tspan fill="{t.muted}"> · </tspan>'
    return sep.join(f'<tspan fill="{color}">{esc(p)}</tspan>' for p in parts)


# ---------------------------------------------------------------- terminal (neofetch)

def render_terminal(t: Theme, logo: list[str], rows: list[tuple[str, str]],
                    stats: list[tuple[str, str]], latest: tuple[str, str] | None,
                    langs: list[tuple[str, float, str]], last_login: str) -> str:
    W, PAD = 1000, 40
    size, mono_w = 14, 14 * 0.6
    key_x, val_x, right = 404, 488, W - PAD
    line_h = 22

    n_lines = 2 + len(rows) + 1 + len(stats) + (1 if latest else 0) + 1 + 1
    top = WINDOW_TOP
    y_login = top + 30
    y_prompt = y_login + 22
    y0 = y_prompt + 42  # 情報欄の1行目
    y_last = y0 + (n_lines - 1) * line_h
    y_end_prompt = y_last + 48
    H = y_end_prompt + 30

    desc = " / ".join(f"{k}: {v}" for k, v in rows + stats)
    if latest:
        desc += f" / Latest: {latest[0]} {latest[1]}"
    desc += " / Langs: " + "、".join(f"{n} {p:.0%}" for n, p, _ in langs)
    out = svg_open(W, H, "cvl のプロフィール（Tera Term で SSH 接続した端末の画面）", desc)
    # カーソルの点滅だけ CSS（動かない環境でも表示されたままになる）。視差効果を減らす設定なら止める
    out.append("""  <style>
    .cur{animation:b 1.1s steps(1,end) infinite}
    @keyframes b{50%{opacity:0}}
    @media (prefers-reduced-motion: reduce){.cur{animation:none}}
  </style>""")
    out.append(f'  <defs><linearGradient id="art" gradientUnits="userSpaceOnUse" x1="{PAD}" y1="0" x2="{PAD + 330}" y2="0">'
               f'<stop offset="0" stop-color="{t.cyan}"/><stop offset="1" stop-color="{t.violet}"/></linearGradient></defs>')
    frame, top = window(t, W, H, "cvl@cloud:~ - Tera Term VT")
    out += frame

    # ログイン直後の1行と、プロンプトに打ち込まれる neofetch
    cmd = "neofetch"
    cmd_x = PAD + prompt_chars() * mono_w
    cmd_w = len(cmd) * mono_w
    steps = len(cmd)
    # 打ち込みは t=0 から幅 0 にしておき、1文字ずつ広げる。<animate> を再生しない環境では全部見える
    t_begin, t_type = 0.45, 0.56
    total = t_begin + t_type
    widths = [0.0] + [cmd_w * i / steps + (2 if i == steps else 0) for i in range(steps + 1)]
    times = [0.0] + [(t_begin + t_type * i / steps) / total for i in range(steps + 1)]
    values = ";".join(f"{w:.1f}" for w in widths)
    key_times = ";".join(f"{k:.3f}" for k in times)
    out.append(f'  <clipPath id="typing"><rect x="{cmd_x - 1:.1f}" y="{y_prompt - 18}" width="{cmd_w + 2:.1f}" height="26">'
               f'<animate attributeName="width" values="{values}" keyTimes="{key_times}" calcMode="discrete" '
               f'dur="{total:.2f}s" fill="freeze"/></rect></clipPath>')
    out.append(f'  <g font-family="{MONO}" font-size="{size}">')
    out.append(f'    <text x="{PAD}" y="{y_login}" fill="{t.sub}">{esc(last_login)}</text>')
    out.append(f'    {prompt_text(t, PAD, y_prompt, mono_w)}')
    out.append(f'    <text x="{cmd_x:.1f}" y="{y_prompt}" fill="{t.text}" clip-path="url(#typing)" '
               f'textLength="{cmd_w:.1f}" lengthAdjust="spacing">{cmd}</text>')
    out.append('  </g>')

    delay = 1.1
    step = 0.045

    # 左：アスキーアートのロゴ
    art_size, art_lh = 11.5, 13.5  # 48 文字 × 0.6em ≒ 331px。ロゴの縦横比に合わせた行の高さ
    art_top = y0 + (y_last - y0 - len(logo) * art_lh) / 2 + art_lh * 0.5
    out.append(f'  <g font-family="{MONO}" font-size="{art_size}" fill="url(#art)">{fade_in(delay)}')
    for i, line in enumerate(logo):
        if line.strip():
            # 空白は詰められてしまうので、幅が同じノーブレークスペースにする
            art = esc(line.replace(" ", "\u00a0"))
            out.append(f'    <text x="{PAD}" y="{art_top + i * art_lh:.1f}">{art}</text>')
    out.append('  </g>')

    # 右：情報欄
    out.append(f'  <g font-family="{MONO}" font-size="{size}">')
    y = y0
    n = 0

    def line_group(body: str) -> None:
        nonlocal y, n
        out.append(f'    <g>{fade_in(delay + 0.15 + n * step)}{body}</g>')
        y += line_h
        n += 1

    line_group(f'<text x="{key_x}" y="{y}" font-weight="700"><tspan fill="{t.cyan}">cvl</tspan>'
               f'<tspan fill="{t.text}">@</tspan><tspan fill="{t.cyan}">cloud</tspan></text>')
    line_group(f'<text x="{key_x}" y="{y}" fill="{t.muted}">{"-" * 9}</text>')

    max_val = right - val_x
    for key, value in rows:
        value = truncate(value, size, max_val, mono=True)
        line_group(f'<text x="{key_x}" y="{y}" fill="{t.cyan}">{esc(key)}</text>'
                   f'<text x="{val_x}" y="{y}">{dotted_tspans(t, value, t.text)}</text>')

    # 区切り：stats
    label_w = text_width("stats", 12, mono=True)
    line_group(f'<text x="{key_x}" y="{y - 1}" font-size="12" fill="{t.muted}">stats</text>'
               f'<line x1="{key_x + label_w + 10:.1f}" y1="{y - 5.5}" x2="{right}" y2="{y - 5.5}" '
               f'stroke="{t.line}" stroke-dasharray="2 4"/>')

    for key, value in stats:
        line_group(f'<text x="{key_x}" y="{y}" fill="{t.cyan}">{esc(key)}</text>'
                   f'<text x="{val_x}" y="{y}">{dotted_tspans(t, value, t.text)}</text>')

    if latest:
        date, title = latest
        title = truncate(title, size, max_val - (len(date) + 2) * mono_w, mono=True)
        line_group(f'<text x="{key_x}" y="{y}" fill="{t.cyan}">Latest</text>'
                   f'<text x="{val_x}" y="{y}"><tspan fill="{t.muted}">{esc(date)}</tspan>'
                   f'<tspan fill="{t.text}">  {esc(title)}</tspan></text>')

    # 言語の割合：色の四角と名前
    parts = [f'<text x="{key_x}" y="{y}" fill="{t.cyan}">Langs</text>']
    lx, legend_size = val_x, 12.5
    for name, share, color in langs:
        label_txt = f"{name} {share:.0%}"
        w = 15 + text_width(label_txt, legend_size, mono=True)
        if lx + w > right:  # 入りきらない分は出さない（割合は desc に全部ある）
            break
        parts.append(f'<rect x="{lx:.1f}" y="{y - 9.5}" width="9" height="9" rx="2" fill="{color}"/>')
        parts.append(f'<text x="{lx + 15:.1f}" y="{y}" font-size="{legend_size}" fill="{t.sub}">{esc(label_txt)}</text>')
        lx += w + 14
    line_group("".join(parts))

    # neofetch の色見本
    swatches = "".join(f'<rect x="{key_x + i * 30}" y="{y - 12}" width="26" height="14" fill="{c}"/>'
                       for i, c in enumerate(t.ansi))
    line_group(swatches)
    out.append('  </g>')

    # 最後のプロンプトと点滅するカーソル
    cur_x = PAD + prompt_chars() * mono_w
    out.append(f'  <g font-family="{MONO}" font-size="{size}">{fade_in(delay + 0.3 + n * step)}')
    out.append(f'    {prompt_text(t, PAD, y_end_prompt, mono_w)}')
    out.append(f'    <rect class="cur" x="{cur_x:.1f}" y="{y_end_prompt - 13}" width="{mono_w:.1f}" height="17" '
               f'fill="{t.text}" opacity="0.85"/>')
    out.append('  </g>')
    out.append('</svg>')
    return "\n".join(out) + "\n"


# ---------------------------------------------------------------- tree ~/stack

def wrap_items(items: list[str], size: float, max_w: float) -> list[list[str]]:
    """「A · B · C」が max_w に収まるように、項目の切れ目で行を分ける。"""
    lines: list[list[str]] = []
    cur: list[str] = []
    for item in items:
        if cur and text_width(" · ".join(cur + [item]), size, mono=True) > max_w:
            lines.append(cur)
            cur = []
        cur.append(item)
    if cur:
        lines.append(cur)
    return lines


def render_stack(t: Theme, stack: list[tuple[str, list[str]]]) -> str:
    W, PAD = 1000, 40
    size, mono_w = 13.5, 13.5 * 0.6
    line_h, wrap_h = 27, 22
    name_x, items_x = PAD + 44, PAD + 196
    max_items_w = W - PAD - 14 - items_x  # 右端はスクロールバーのぶん空ける

    wrapped = [(name, wrap_items(items, size, max_items_w)) for name, items in stack]
    top = WINDOW_TOP
    y_prompt = top + 32
    y_root = y_prompt + 32
    y_first = y_root + line_h
    rows_h = sum(line_h + (len(lines) - 1) * wrap_h for _, lines in wrapped)
    y_summary = y_first + rows_h + 16
    H = y_summary + 30

    files = sum(len(items) for _, items in stack)
    summary = f"{len(stack)} directories, {files} files"
    desc = " / ".join(f"{d}: {', '.join(items)}" for d, items in stack)
    out = svg_open(W, H, "cvl の技術スタック", desc)
    frame, top = window(t, W, H, "cvl@cloud:~ - Tera Term VT")
    out += frame
    out.append(f'  <g font-family="{MONO}" font-size="{size}">')
    out.append(f'    {prompt_text(t, PAD, y_prompt, mono_w)}')
    out.append(f'    <text x="{PAD + prompt_chars() * mono_w:.1f}" y="{y_prompt}" fill="{t.text}">tree ~/stack</text>')
    out.append(f'    <text x="{PAD}" y="{y_root}" fill="{t.violet}" font-weight="700">~/stack</text>')

    # 枝は文字ではなく線で描く（フォントによって罫線の幅が変わるため）
    trunk_x = PAD + 8
    y = y_first
    mids = []
    for name, lines in wrapped:
        mid = y - 4.5
        mids.append(mid)
        out.append(f'    <path d="M{trunk_x} {mid} H{name_x - 10}" stroke="{t.line}" stroke-width="1.5" fill="none"/>')
        out.append(f'    <text x="{name_x}" y="{y}" fill="{t.cyan}" font-weight="700">{esc(name)}/</text>')
        for j, items in enumerate(lines):
            out.append(f'    <text x="{items_x}" y="{y + j * wrap_h}">{dotted_tspans(t, " · ".join(items), t.text)}</text>')
        y += line_h + (len(lines) - 1) * wrap_h
    out.append(f'    <path d="M{trunk_x} {y_root + 7} V{mids[-1]}" stroke="{t.line}" stroke-width="1.5" fill="none"/>')
    out.append(f'    <text x="{PAD}" y="{y_summary}" fill="{t.muted}">{esc(summary)}</text>')
    out.append('  </g>')
    out.append('</svg>')
    return "\n".join(out) + "\n"


# ---------------------------------------------------------------- works

def chips(t: Theme, tags: list[str], x: float, y: float, h: int = 22, size: float = 11.5) -> tuple[list[str], float]:
    out = []
    for tag in tags:
        w = text_width(tag, size, mono=True) + 20
        out.append(f'  <rect x="{x:.1f}" y="{y}" width="{w:.1f}" height="{h}" rx="{h / 2}" '
                   f'fill="{t.panel}" stroke="{t.panel_border}"/>')
        out.append(f'  <text x="{x + w / 2:.1f}" y="{y + h / 2 + size * 0.36:.1f}" text-anchor="middle" '
                   f'font-family="{MONO}" font-size="{size}" fill="{t.sub}">{esc(tag)}</text>')
        x += w + 8
    return out, x


def render_work(t: Theme, work: dict) -> str:
    featured = work.get("featured", False)
    W = 1000 if featured else 490
    PAD = 26
    desc_size, desc_lh = 13.5, 20
    desc_w = 520 if featured else W - PAD * 2
    lines = wrap(work["desc"], desc_size, desc_w, 3 if featured else 2)
    top = COMPACT_TOP
    y_kind, y_name, y_desc = top + 38, top + 68, top + 96
    y_foot = y_desc + (len(lines) - 1) * desc_lh + 22 if featured else y_desc + desc_lh + 22
    H = y_foot + 22 + 20

    label = f'{work["name"]}（{work["kind"]}）'
    out = svg_open(W, H, label, work["desc"])
    frame, top = window(t, W, H, f'cvl@cloud:~/works/{work["slug"]}', compact=True)
    out += frame
    out.append(f'  <text x="{PAD}" y="{y_kind}" font-family="{MONO}" font-size="11.5" letter-spacing="1.5" '
               f'fill="{t.cyan}">{esc(work["kind"].upper())}</text>')
    out.append(f'  <text x="{PAD}" y="{y_name}" font-family="{SANS}" font-size="21" font-weight="700" '
               f'fill="{t.text}">{esc(work["name"])}</text>')
    for i, line in enumerate(lines):
        out.append(f'  <text x="{PAD}" y="{y_desc + i * desc_lh}" font-family="{SANS}" font-size="{desc_size}" '
                   f'fill="{t.sub}">{esc(line)}</text>')
    chip_parts, _ = chips(t, work["tags"], PAD, y_foot)
    out += chip_parts
    cta_x = (PAD + desc_w) if featured else (W - PAD)
    out.append(f'  <text x="{cta_x}" y="{y_foot + 15.5}" text-anchor="end" font-family="{MONO}" font-size="13" '
               f'font-weight="700" fill="{t.cyan}">{esc(work["cta"])}</text>')

    if featured and work.get("tools"):
        # 右側：MCP サーバーが提供するツールの一覧
        px, py, pw = 600, top + 20, W - 600 - PAD
        ph = H - py - 20
        out.append(f'  <rect x="{px}" y="{py}" width="{pw}" height="{ph}" rx="6" fill="{t.panel}" stroke="{t.panel_border}"/>')
        out.append(f'  <text x="{px + 20}" y="{py + 28}" font-family="{MONO}" font-size="12" fill="{t.muted}">'
                   f'# tools (read-only)</text>')
        tools = work["tools"]
        per_col = (len(tools) + 1) // 2
        for i, tool in enumerate(tools):
            col, row = divmod(i, per_col)
            tx = px + 20 + col * (pw / 2)
            ty = py + 56 + row * 24
            out.append(f'  <rect x="{tx:.1f}" y="{ty - 8}" width="6" height="6" rx="1" fill="{t.cyan}"/>')
            out.append(f'  <text x="{tx + 14:.1f}" y="{ty}" font-family="{MONO}" font-size="12.5" fill="{t.text}">'
                       f'{esc(tool)}</text>')
    out.append('</svg>')
    return "\n".join(out) + "\n"


# ---------------------------------------------------------------- youtube

def render_channel(t: Theme, ch: dict, rows: list[tuple[str, str]]) -> str:
    """YouTube チャンネルの横長カード。左にチャンネルの説明、右に動画の数などの表を置く。"""
    W, PAD = 1000, 26
    desc_size, desc_lh = 13.5, 20
    desc_w = 520
    lines = wrap(ch["desc"], desc_size, desc_w, 3)
    top = COMPACT_TOP
    y_kind, y_name, y_desc = top + 38, top + 68, top + 96
    y_foot = y_desc + (len(lines) - 1) * desc_lh + 22
    H = y_foot + 22 + 20

    label = f'{ch["name"]}（YouTube チャンネル {ch["handle"]}）'
    desc = ch["desc"] + " / " + " / ".join(f"{k}: {v}" for k, v in rows)
    out = svg_open(W, H, label, desc)
    frame, top = window(t, W, H, f'cvl@cloud:~/youtube/{ch["handle"]}', compact=True)
    out += frame
    out.append(f'  <text x="{PAD}" y="{y_kind}" font-family="{MONO}" font-size="11.5" letter-spacing="1.5" '
               f'fill="{t.cyan}">{esc(ch["kind"].upper())}</text>')
    out.append(f'  <text x="{PAD}" y="{y_name}" font-family="{SANS}" font-size="21" font-weight="700" '
               f'fill="{t.text}">{esc(ch["name"])}</text>')
    handle_x = PAD + text_width(ch["name"], 21) + 14
    out.append(f'  <text x="{handle_x:.1f}" y="{y_name}" font-family="{MONO}" font-size="13.5" '
               f'fill="{t.muted}">{esc(ch["handle"])}</text>')
    for i, line in enumerate(lines):
        out.append(f'  <text x="{PAD}" y="{y_desc + i * desc_lh}" font-family="{SANS}" font-size="{desc_size}" '
                   f'fill="{t.sub}">{esc(line)}</text>')
    chip_parts, _ = chips(t, ch["tags"], PAD, y_foot)
    out += chip_parts
    out.append(f'  <text x="{PAD + desc_w}" y="{y_foot + 15.5}" text-anchor="end" font-family="{MONO}" font-size="13" '
               f'font-weight="700" fill="{t.cyan}">{esc(ch["cta"])}</text>')

    # 右側：動画とショートの数、最後に投稿した日
    px, py, pw = 600, top + 20, W - 600 - PAD
    ph = H - py - 20
    out.append(f'  <rect x="{px}" y="{py}" width="{pw}" height="{ph}" rx="6" fill="{t.panel}" stroke="{t.panel_border}"/>')
    out.append(f'  <text x="{px + 20}" y="{py + 28}" font-family="{MONO}" font-size="12" fill="{t.muted}"># uploads</text>')
    for i, (key, value) in enumerate(rows):
        ry = py + 58 + i * 26
        out.append(f'  <rect x="{px + 20}" y="{ry - 8}" width="6" height="6" rx="1" fill="{t.cyan}"/>')
        out.append(f'  <text x="{px + 34}" y="{ry}" font-family="{MONO}" font-size="12.5" fill="{t.cyan}">{esc(key)}</text>')
        out.append(f'  <text x="{px + 120}" y="{ry}" font-family="{MONO}" font-size="12.5" fill="{t.text}">{esc(value)}</text>')
    out.append('</svg>')
    return "\n".join(out) + "\n"


def split_title(title: str) -> tuple[str, str]:
    """「本題｜副題」「本題【副題】」を (本題, 副題) に分ける。分けられなければ副題は空。"""
    main, sep, sub = title.partition("｜")
    if not sep:
        main, sep, sub = title.partition("【")
        sub = sep + sub
    main, sub = main.strip(), sub.strip()
    return (main, sub) if main and sub else (title, "")


def render_video(t: Theme, video: dict, date: str, thumb_b64: str) -> str:
    """動画1本のカード。README で3枚を横に並べる。

    サムネイルは base64 で埋め込む（<img> で表示される SVG は外の画像を読めないため）。
    YouTube の hqdefault は 480×360 で、16:9 の動画は上下に黒い帯が入っている。
    16:9 の枠に slice で収めると、その帯がちょうど切り落とされる。"""
    W, PAD = 400, 14
    top = COMPACT_TOP
    tx, ty, tw = PAD, top + PAD, W - PAD * 2
    th = tw * 9 / 16
    title_size, title_lh = 17, 24
    # 本題と副題がそれぞれ1行に収まるなら、そこで改行して副題を薄くする
    main, sub = split_title(video["title"])
    if sub and all(text_width(s, title_size) <= tw - 4 for s in (main, sub)):
        lines, sub_line = [main], sub
    else:
        lines, sub_line = wrap(video["title"], title_size, tw - 4, 2), None
    y_title = ty + th + 30
    y_foot = y_title + title_lh + 32  # タイトルが1行でも2行ぶん空ける（3枚の高さをそろえる）
    H = y_foot + 18

    out = svg_open(W, H, video["title"], f'{date} 公開の動画: {video["title"]}')
    frame, top = window(t, W, H, f'cvl@cloud:~/youtube/{video["id"]}', compact=True)
    out += frame
    out.append(f'  <clipPath id="thumb"><rect x="{tx}" y="{ty}" width="{tw}" height="{th:.2f}" rx="6"/></clipPath>')
    out.append(f'  <rect x="{tx}" y="{ty}" width="{tw}" height="{th:.2f}" rx="6" fill="#000000"/>')
    out.append(f'  <image x="{tx}" y="{ty}" width="{tw}" height="{th:.2f}" preserveAspectRatio="xMidYMid slice" '
               f'clip-path="url(#thumb)" href="data:image/jpeg;base64,{thumb_b64}"/>')
    out.append(f'  <rect x="{tx + 0.5}" y="{ty + 0.5}" width="{tw - 1}" height="{th - 1:.2f}" rx="5.5" fill="none" '
               f'stroke="{t.panel_border}"/>')
    for i, line in enumerate(lines):
        out.append(f'  <text x="{tx + 2}" y="{y_title + i * title_lh}" font-family="{SANS}" font-size="{title_size}" '
                   f'font-weight="700" fill="{t.text}">{esc(line)}</text>')
    if sub_line:
        out.append(f'  <text x="{tx + 2}" y="{y_title + title_lh}" font-family="{SANS}" font-size="{title_size - 2}" '
                   f'fill="{t.sub}">{esc(sub_line)}</text>')
    out.append(f'  <text x="{tx + 2}" y="{y_foot}" font-family="{MONO}" font-size="12.5" fill="{t.muted}">{esc(date)}</text>')
    out.append(f'  <text x="{W - PAD - 2}" y="{y_foot}" text-anchor="end" font-family="{MONO}" font-size="13" '
               f'font-weight="700" fill="{t.cyan}">▶ watch</text>')
    out.append('</svg>')
    return "\n".join(out) + "\n"
