"""README に載せるターミナル風の SVG を作る。

ダーク・ライトの2つのテーマを同じ関数で描き、README では <picture> で GitHub の表示モードに合わせて切り替える。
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


@dataclass(frozen=True)
class Theme:
    name: str
    bg: str
    bar: str
    border: str
    panel: str
    panel_border: str
    text: str
    sub: str
    muted: str
    cyan: str
    violet: str
    ansi: tuple[str, ...]  # neofetch の最後に並べる色見本


DARK = Theme(
    "dark", bg="#0b1220", bar="#0f1a2e", border="#1e2a44", panel="#111c33", panel_border="#2b3a5c",
    text="#e2e8f0", sub="#94a3b8", muted="#64748b", cyan="#22d3ee", violet="#a78bfa",
    ansi=("#334155", "#f87171", "#34d399", "#fbbf24", "#60a5fa", "#a78bfa", "#22d3ee", "#e2e8f0"),
)
LIGHT = Theme(
    "light", bg="#ffffff", bar="#f6f8fa", border="#d0d7de", panel="#f6f8fa", panel_border="#d0d7de",
    text="#1f2328", sub="#59636e", muted="#818b98", cyan="#0e7490", violet="#6d28d9",
    ansi=("#d0d7de", "#dc2626", "#16a34a", "#d97706", "#2563eb", "#7c3aed", "#0891b2", "#1f2328"),
)
THEMES = (DARK, LIGHT)
DOTS = ("#ff5f57", "#febc2e", "#28c840")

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
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" '
           f'role="img" aria-labelledby="t d">',
           f'  <title id="t">{esc(label)}</title>',
           f'  <desc id="d">{esc(desc or label)}</desc>']
    return out


def window(t: Theme, w: int, h: int, title: str, bar_h: int, rx: int = 14, dot_r: float = 6,
           title_align: str = "middle") -> list[str]:
    """角丸のウィンドウ枠と、信号機の3つの丸が付いたタイトルバー。"""
    dot_gap = dot_r * 3.3
    out = [
        f'  <clipPath id="win"><rect width="{w}" height="{h}" rx="{rx}"/></clipPath>',
        '  <g clip-path="url(#win)">',
        f'    <rect width="{w}" height="{h}" fill="{t.bg}"/>',
        f'    <rect width="{w}" height="{bar_h}" fill="{t.bar}"/>',
        f'    <line x1="0" y1="{bar_h - 0.5}" x2="{w}" y2="{bar_h - 0.5}" stroke="{t.border}"/>',
        '  </g>',
        f'  <rect x="0.5" y="0.5" width="{w - 1}" height="{h - 1}" rx="{rx - 0.5}" fill="none" stroke="{t.border}"/>',
    ]
    for i, color in enumerate(DOTS):
        out.append(f'  <circle cx="{dot_r * 3 + i * dot_gap:.1f}" cy="{bar_h / 2}" r="{dot_r}" fill="{color}"/>')
    size = 13 if bar_h >= 40 else 12
    if title_align == "middle":
        out.append(f'  <text x="{w / 2}" y="{bar_h / 2 + size * 0.36:.1f}" text-anchor="middle" '
                   f'font-family="{MONO}" font-size="{size}" fill="{t.muted}">{esc(title)}</text>')
    else:
        x = dot_r * 3 + 2 * dot_gap + dot_r * 3.2
        out.append(f'  <text x="{x:.1f}" y="{bar_h / 2 + size * 0.36:.1f}" '
                   f'font-family="{MONO}" font-size="{size}" fill="{t.muted}">{esc(title)}</text>')
    return out


def prompt_tspans(t: Theme) -> str:
    return (f'<tspan fill="{t.cyan}">cvl@cloud</tspan><tspan fill="{t.muted}">:</tspan>'
            f'<tspan fill="{t.violet}">~</tspan><tspan fill="{t.muted}">$</tspan> ')


PROMPT_CHARS = len("cvl@cloud:~$ ")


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
                    langs: list[tuple[str, float, str]]) -> str:
    W, PAD, BAR = 1000, 40, 40
    size, mono_w = 14, 14 * 0.6
    key_x, val_x, right = 404, 488, W - PAD
    line_h = 22
    y_prompt = BAR + 42
    y0 = y_prompt + 42  # 情報欄の1行目

    n_lines = 2 + len(rows) + 1 + len(stats) + (1 if latest else 0) + 1 + 1
    y_last = y0 + (n_lines - 1) * line_h
    y_end_prompt = y_last + 48
    H = y_end_prompt + 30

    label = "cvl のプロフィール"
    desc = " / ".join(f"{k}: {v}" for k, v in rows + stats)
    if latest:
        desc += f" / Latest: {latest[0]} {latest[1]}"
    desc += " / Langs: " + "、".join(f"{n} {p:.0%}" for n, p, _ in langs)
    out = svg_open(W, H, label, desc)
    # カーソルの点滅だけ CSS（動かない環境でも表示されたままになる）。視差効果を減らす設定なら止める
    out.append("""  <style>
    .cur{animation:b 1.1s steps(1,end) infinite}
    @keyframes b{50%{opacity:0}}
    @media (prefers-reduced-motion: reduce){.cur{animation:none}}
  </style>""")
    out.append(f'  <defs><linearGradient id="art" gradientUnits="userSpaceOnUse" x1="{PAD}" y1="0" x2="{PAD + 330}" y2="0">'
               f'<stop offset="0" stop-color="{t.cyan}"/><stop offset="1" stop-color="{t.violet}"/></linearGradient></defs>')
    out += window(t, W, H, "cvl@cloud: ~ — neofetch", BAR)

    # 1行目：プロンプトと、打ち込まれる neofetch
    cmd = "neofetch"
    cmd_x = PAD + PROMPT_CHARS * mono_w
    cmd_w = len(cmd) * mono_w
    steps = len(cmd)
    # 打ち込みは t=0 から幅 0 にしておき、1文字ずつ広げる。<animate> を再生しない環境では全部見える
    t_begin, t_type = 0.35, 0.56
    total = t_begin + t_type
    widths = [0.0] + [cmd_w * i / steps - (0 if i < steps else -2) for i in range(steps + 1)]
    times = [0.0] + [(t_begin + t_type * i / steps) / total for i in range(steps + 1)]
    values = ";".join(f"{w:.1f}" for w in widths)
    key_times = ";".join(f"{k:.3f}" for k in times)
    out.append(f'  <clipPath id="typing"><rect x="{cmd_x - 1:.1f}" y="{y_prompt - 18}" width="{cmd_w + 2:.1f}" height="26">'
               f'<animate attributeName="width" values="{values}" keyTimes="{key_times}" calcMode="discrete" '
               f'dur="{total:.2f}s" fill="freeze"/></rect></clipPath>')
    out.append(f'  <g font-family="{MONO}" font-size="{size}">')
    out.append(f'    <text x="{PAD}" y="{y_prompt}" textLength="{PROMPT_CHARS * mono_w - mono_w:.1f}" '
               f'lengthAdjust="spacing">{prompt_tspans(t)}</text>')
    out.append(f'    <text x="{cmd_x:.1f}" y="{y_prompt}" fill="{t.text}" clip-path="url(#typing)" '
               f'textLength="{cmd_w:.1f}" lengthAdjust="spacing">{cmd}</text>')
    out.append('  </g>')

    delay = 1.0
    step = 0.045

    # 左：アスキーアートのロゴ
    art_size, art_lh = 11.5, 13.5  # 48 文字 × 0.6em ≒ 331px。ロゴの縦横比に合わせた行の高さ
    art_top = y0 + (y_last - y0 - len(logo) * art_lh) / 2 + art_lh * 0.5
    out.append(f'  <g font-family="{MONO}" font-size="{art_size}" fill="url(#art)">'
               f'{fade_in(delay)}')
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
               f'<tspan fill="{t.text}">@</tspan><tspan fill="{t.cyan}">github</tspan></text>')
    line_group(f'<text x="{key_x}" y="{y}" fill="{t.muted}">{"-" * 10}</text>')

    max_val = right - val_x
    for key, value in rows:
        value = truncate(value, size, max_val, mono=True)
        line_group(f'<text x="{key_x}" y="{y}" fill="{t.cyan}">{esc(key)}</text>'
                   f'<text x="{val_x}" y="{y}">{dotted_tspans(t, value, t.text)}</text>')

    # 区切り：stats
    label_w = text_width("stats", 12, mono=True)
    line_group(f'<text x="{key_x}" y="{y - 1}" font-size="12" fill="{t.muted}">stats</text>'
               f'<line x1="{key_x + label_w + 10:.1f}" y1="{y - 5.5}" x2="{right}" y2="{y - 5.5}" '
               f'stroke="{t.border}" stroke-dasharray="2 4"/>')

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
    swatches = "".join(f'<rect x="{key_x + i * 30}" y="{y - 12}" width="26" height="14" rx="2" fill="{c}"/>'
                       for i, c in enumerate(t.ansi))
    line_group(swatches)
    out.append('  </g>')

    # 最後のプロンプトと点滅するカーソル
    cur_x = PAD + PROMPT_CHARS * mono_w
    out.append(f'  <g font-family="{MONO}" font-size="{size}">{fade_in(delay + 0.3 + n * step)}')
    out.append(f'    <text x="{PAD}" y="{y_end_prompt}" textLength="{PROMPT_CHARS * mono_w - mono_w:.1f}" '
               f'lengthAdjust="spacing">{prompt_tspans(t)}</text>')
    out.append(f'    <rect class="cur" x="{cur_x:.1f}" y="{y_end_prompt - 13}" width="{mono_w:.1f}" height="17" '
               f'fill="{t.cyan}" opacity="0.85"/>')
    out.append('  </g>')
    out.append('</svg>')
    return "\n".join(out) + "\n"


# ---------------------------------------------------------------- tree ~/stack

def render_stack(t: Theme, stack: list[tuple[str, list[str]]]) -> str:
    W, PAD, BAR = 1000, 40, 40
    size, mono_w = 13.5, 13.5 * 0.6
    line_h = 27
    y_prompt = BAR + 40
    y_root = y_prompt + 34
    y_first = y_root + line_h
    y_summary = y_first + len(stack) * line_h + 16
    H = y_summary + 30
    name_x, items_x = PAD + 44, PAD + 196

    files = sum(len(items) for _, items in stack)
    summary = f"{len(stack)} directories, {files} files"
    desc = " / ".join(f"{d}: {', '.join(items)}" for d, items in stack)
    out = svg_open(W, H, "cvl の技術スタック", desc)
    out += window(t, W, H, "~/stack — tree", BAR)
    out.append(f'  <g font-family="{MONO}" font-size="{size}">')
    out.append(f'    <text x="{PAD}" y="{y_prompt}" textLength="{PROMPT_CHARS * mono_w - mono_w:.1f}" '
               f'lengthAdjust="spacing">{prompt_tspans(t)}</text>')
    out.append(f'    <text x="{PAD + PROMPT_CHARS * mono_w:.1f}" y="{y_prompt}" fill="{t.text}">tree ~/stack</text>')
    out.append(f'    <text x="{PAD}" y="{y_root}" fill="{t.violet}" font-weight="700">~/stack</text>')

    # 枝は文字ではなく線で描く（フォントによって罫線の幅が変わるため）
    trunk_x = PAD + 8
    last_mid = y_first + (len(stack) - 1) * line_h - 4.5
    out.append(f'    <path d="M{trunk_x} {y_root + 7} V{last_mid}" stroke="{t.border}" stroke-width="1.5" fill="none"/>')
    for i, (name, items) in enumerate(stack):
        y = y_first + i * line_h
        mid = y - 4.5
        out.append(f'    <path d="M{trunk_x} {mid} H{name_x - 10}" stroke="{t.border}" stroke-width="1.5" fill="none"/>')
        out.append(f'    <text x="{name_x}" y="{y}" fill="{t.cyan}" font-weight="700">{esc(name)}/</text>')
        value = " · ".join(items)
        if items_x + text_width(value, size, mono=True) > W - PAD:
            print(f"warning: stack の {name} が枠からはみ出すかもしれません")
        out.append(f'    <text x="{items_x}" y="{y}">{dotted_tspans(t, value, t.text)}</text>')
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
    BAR, PAD = 34, 26
    desc_size, desc_lh = 13.5, 20
    desc_w = 520 if featured else W - PAD * 2
    lines = wrap(work["desc"], desc_size, desc_w, 3 if featured else 2)
    y_kind, y_name, y_desc = BAR + 36, BAR + 66, BAR + 94
    y_foot = y_desc + (len(lines) - 1) * desc_lh + 22 if featured else y_desc + desc_lh + 22
    H = y_foot + 22 + 20

    label = f'{work["name"]}（{work["kind"]}）'
    out = svg_open(W, H, label, work["desc"])
    out += window(t, W, H, f'~/works/{work["slug"]}', BAR, rx=12, dot_r=5, title_align="start")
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
        px, py, pw = 600, BAR + 20, W - 600 - PAD
        ph = H - py - 20
        out.append(f'  <rect x="{px}" y="{py}" width="{pw}" height="{ph}" rx="10" fill="{t.panel}" stroke="{t.panel_border}"/>')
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
