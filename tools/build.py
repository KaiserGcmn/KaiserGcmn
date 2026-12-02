#!/usr/bin/env python3
"""Build the profile README cards (black / red / steel HUD).

    python tools/build.py            # all cards, activity needs a token
    GH_TOKEN=... python tools/build.py

header.svg and stack.svg come from the settings below. activity.svg is
drawn from the GitHub contribution calendar and is rebuilt every day by
.github/workflows/profile.yml. Fonts are JetBrains Mono subsets embedded
in each SVG, so the cards look the same for every viewer.
"""
import base64
import datetime as dt
import io
import json
import os
import urllib.request
from pathlib import Path

from fontTools import subset
from fontTools.ttLib import TTFont

ROOT = Path(__file__).resolve().parent.parent
ASSETS = ROOT / "assets"
FONTS = ROOT / "tools" / "fonts"

# ------------------------------------------------------------- settings
LOGIN = "KaiserGcmn"
NAME = "KAISER"
ROLE = "Computer engineering student"
SETUP = [("OS", "Devuan GNU/Linux"), ("WM", "dwm"),
         ("EDITOR", "VS Code"), ("SHELL", "bash")]
LANGUAGES = [("C++", ".cpp .hpp"), ("C#", ".cs"),
             ("Python", ".py"), ("Rust", ".rs")]

# ------------------------------------------------------------- palette
RED = "#ff4050"
STEEL = "#a9bbc5"
DIM = "#6f7e87"
EDGE = "#26313a"
TEXT = "#eef3f5"
LEVELS = {"NONE": "#12181c", "FIRST_QUARTILE": "#5a1620",
          "SECOND_QUARTILE": "#8e1f2c", "THIRD_QUARTILE": "#c92e3e",
          "FOURTH_QUARTILE": RED}
ADV = 0.6  # JetBrains Mono advance width in em
W = 960


# ------------------------------------------------------------- helpers
def font_face(family, ttf, text):
    opts = subset.Options()
    opts.flavor = "woff"
    opts.layout_features = ["kern"]
    opts.name_IDs = ["*"]
    opts.notdef_outline = True
    font = TTFont(FONTS / ttf)
    sub = subset.Subsetter(opts)
    sub.populate(text=text + " ")
    sub.subset(font)
    buf = io.BytesIO()
    font.flavor = "woff"
    font.save(buf)
    b64 = base64.b64encode(buf.getvalue()).decode()
    return (f"@font-face{{font-family:'{family}';"
            f"src:url(data:font/woff;base64,{b64}) format('woff');}}")


def fonts(xb="", bd="", md=""):
    css = ""
    if xb:
        css += font_face("JB-XB", "JetBrainsMono-ExtraBold.ttf", xb)
    if bd:
        css += font_face("JB-BD", "JetBrainsMono-Bold.ttf", bd)
    if md:
        css += font_face("JB-MD", "JetBrainsMono-Medium.ttf", md)
    return css + "text{font-variant-ligatures:none}"


def chamfer(x, y, w, h, c):
    """Box with the top-left and bottom-right corners cut."""
    return (f"M{x + c},{y} H{x + w} V{y + h - c} L{x + w - c},{y + h} "
            f"H{x} V{y + c} Z")


def width(text, size, spacing=0):
    return len(text) * (size * ADV + spacing)


def svg(h, style, body, title):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" '
            f'height="{h}" viewBox="0 0 {W} {h}" role="img" '
            f'aria-label="{title}">\n<title>{title}</title>\n'
            f'<style>{style}</style>\n{body}\n</svg>\n')


def panel(h, c, key, fade=.5):
    """Black chamfered panel, faded dot grid, red corner cuts and rail."""
    p = chamfer(.5, .5, W - 1, h - 1, c)
    return f"""<defs>
  <pattern id="{key}-dots" width="16" height="16" patternUnits="userSpaceOnUse">
    <circle cx="8" cy="8" r="1" fill="{STEEL}"/>
  </pattern>
  <linearGradient id="{key}-fade" x1="0" x2="1">
    <stop offset="{fade}" stop-color="#fff" stop-opacity="0"/>
    <stop offset="1" stop-color="#fff"/>
  </linearGradient>
  <mask id="{key}-mask"><rect width="{W}" height="{h}" fill="url(#{key}-fade)"/></mask>
  <clipPath id="{key}-clip"><path d="{p}"/></clipPath>
</defs>
<path d="{p}" fill="#000"/>
<rect width="{W}" height="{h}" fill="url(#{key}-dots)" opacity=".1"
      mask="url(#{key}-mask)" clip-path="url(#{key}-clip)"/>
<path d="{p}" fill="none" stroke="{EDGE}"/>
<path d="M.5,{c + .5} L{c + .5},.5" stroke="{RED}" stroke-width="2"/>
<path d="M{W - c - .5},{h - .5} L{W - .5},{h - c - .5}" stroke="{RED}" stroke-width="2"/>
<rect x="0" y="{c + 14}" width="4" height="{h - 2 * c - 28}" fill="{RED}"/>"""


def label(x, y, text, color=RED, size=12, anchor="start"):
    return (f'<text x="{x}" y="{y}" font-family="JB-BD" font-size="{size}" '
            f'letter-spacing="2" fill="{color}" text-anchor="{anchor}">'
            f'{text}</text>')


# ------------------------------------------------------------- header
def header():
    h, x0 = 260, 56
    size, sp = 78, 8
    sx = 640
    lw = max(len(k) for k, _ in SETUP) * (12 * ADV + 2) + 22
    style = fonts(xb=NAME,
                  bd="GITHUB/" + LOGIN.upper() + "".join(k for k, _ in SETUP),
                  md=ROLE + "".join(v for _, v in SETUP))
    style += (".blink{animation:b 1.1s steps(1) infinite}"
              "@keyframes b{50%{opacity:0}}")
    rows = "\n".join(
        label(sx + 32, 88 + i * 36, k)
        + f'<text x="{sx + 32 + lw}" y="{88 + i * 36}" font-family="JB-MD" '
          f'font-size="15" fill="{STEEL}">{v}</text>'
        for i, (k, v) in enumerate(SETUP))
    body = f"""{panel(h, 22, "h", .45)}
{label(x0, 68, "GITHUB/" + LOGIN.upper(), DIM)}
<text x="{x0 - 4}" y="152" font-family="JB-XB" font-size="{size}"
      letter-spacing="{sp}" fill="{TEXT}">{NAME}</text>
<rect class="blink" x="{x0 + width(NAME, size, sp) + 2}" y="98" width="30" height="56" fill="{RED}"/>
<text x="{x0}" y="194" font-family="JB-MD" font-size="20" fill="{STEEL}">{ROLE}</text>
<defs><linearGradient id="rule" x1="0" x2="1">
  <stop offset="0" stop-color="{RED}"/><stop offset="1" stop-color="{RED}" stop-opacity="0"/>
</linearGradient></defs>
<rect x="{x0}" y="212" width="340" height="2" fill="url(#rule)"/>
<path d="M{sx},58 V202" stroke="{EDGE}"/>
<path d="M{sx - 3},58 h6 M{sx - 3},202 h6" stroke="{RED}"/>
{rows}"""
    return svg(h, style, body, f"{NAME}, {ROLE}")


# ------------------------------------------------------------- stack
def stack():
    h, x0, col0 = 124, 56, 236
    seg = (W - 48 - col0) / len(LANGUAGES)
    style = fonts(xb="".join(n for n, _ in LANGUAGES), bd="LANGUAGES",
                  md="".join(e for _, e in LANGUAGES))
    parts = [label(x0, h / 2 + 4.5, "LANGUAGES")]
    for i, (name, ext) in enumerate(LANGUAGES):
        x = col0 + i * seg
        parts.append(
            f'<path d="M{x},34 V{h - 34}" stroke="{EDGE}"/>'
            f'<rect x="{x - 1}" y="34" width="3" height="10" fill="{RED}"/>'
            f'<text x="{x + 20}" y="{h / 2 + 1}" font-family="JB-XB" '
            f'font-size="24" fill="{TEXT}">{name}</text>'
            f'<text x="{x + 20}" y="{h / 2 + 24}" font-family="JB-MD" '
            f'font-size="13" fill="{DIM}">{ext}</text>')
    body = panel(h, 18, "s", .55) + "\n" + "\n".join(parts)
    langs = ", ".join(n for n, _ in LANGUAGES)
    return svg(h, style, body, f"Languages: {langs}")


# ------------------------------------------------------------- activity
QUERY = """query($login: String!) { user(login: $login) {
  contributionsCollection { totalCommitContributions
    contributionCalendar { totalContributions weeks { contributionDays {
      date contributionCount contributionLevel } } } } } }"""


def fetch(token):
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": QUERY,
                         "variables": {"login": LOGIN}}).encode(),
        headers={"Authorization": f"bearer {token}",
                 "Content-Type": "application/json",
                 "User-Agent": "profile-cards"})
    with urllib.request.urlopen(req, timeout=30) as r:
        data = json.load(r)
    if "errors" in data:
        raise SystemExit(f"GraphQL error: {data['errors']}")
    return data["data"]["user"]["contributionsCollection"]


def streaks(days):
    """Current and longest run of days with contributions."""
    longest = run = 0
    for d in days:
        run = run + 1 if d["contributionCount"] else 0
        longest = max(longest, run)
    current = 0
    tail = list(reversed(days))
    if tail and not tail[0]["contributionCount"]:
        tail = tail[1:]  # today may still be empty
    for d in tail:
        if not d["contributionCount"]:
            break
        current += 1
    return current, longest


def activity(coll, today):
    cal = coll["contributionCalendar"]
    weeks = cal["weeks"]
    days = [d for wk in weeks for d in wk["contributionDays"]]
    current, longest = streaks(days)
    best = max((d["contributionCount"] for d in days), default=0)

    x0 = 56
    gx, gy, cell, step = 100, 96, 12, 15
    sy, sh = gy + 7 * step + 14, 34  # weekly line chart
    ry = sy + sh + 30                 # readouts
    h = ry + 96

    stats = [(f"{cal['totalContributions']:,}", "CONTRIBUTIONS"),
             (f"{coll['totalCommitContributions']:,}", "COMMITS"),
             (f"{current}d", "CURRENT STREAK"),
             (f"{longest}d", "LONGEST STREAK"),
             (f"{best}", "BEST DAY")]
    months = []
    last_x = -99
    for i, wk in enumerate(weeks):
        first = dt.date.fromisoformat(wk["contributionDays"][0]["date"])
        x = gx + i * step
        if first.day <= 7 and x - last_x > 36:
            months.append((x, first.strftime("%b").upper()))
            last_x = x
    updated = "UPDATED " + today.isoformat()
    bold = ("ACTIVITY" + "LAST 12 MONTHS" + "MONWEDFRI" + "LESSMORE"
            + "".join(m for _, m in months) + "".join(l for _, l in stats)
            + updated)
    style = fonts(xb="".join(v for v, _ in stats), bd=bold)
    style += (".now{animation:p 1.6s ease-in-out infinite}"
              "@keyframes p{50%{stroke-opacity:.15}}")

    parts = [label(x0, 50, "ACTIVITY"),
             label(x0 + 118, 50, "LAST 12 MONTHS", DIM, 11)]
    # legend, right aligned
    lx = W - 48 - 5 * 15 - 44
    parts.append(label(lx - 10, 50, "LESS", DIM, 10, "end"))
    for i, colour in enumerate(LEVELS.values()):
        parts.append(f'<path d="{chamfer(lx + i * 15, 40, 11, 11, 3)}" '
                     f'fill="{colour}"/>')
    parts.append(label(lx + 5 * 15 + 6, 50, "MORE", DIM, 10))

    for x, m in months:
        parts.append(label(x, gy - 10, m, DIM, 10))
    for r, wd in ((1, "MON"), (3, "WED"), (5, "FRI")):
        parts.append(label(x0, gy + r * step + 10, wd, DIM, 10))

    for i, wk in enumerate(weeks):
        for d in wk["contributionDays"]:
            r = dt.date.fromisoformat(d["date"]).isoweekday() % 7  # Sun=0
            x, y = gx + i * step, gy + r * step
            n = d["contributionCount"]
            tip = f'<title>{d["date"]}: {n}</title>'
            if d is days[-1]:  # latest day in the calendar
                parts.append(
                    f'<path class="now" d="{chamfer(x - 2, y - 2, cell + 4, cell + 4, 4)}" '
                    f'fill="none" stroke="{RED}" stroke-width="1.5"/>')
            parts.append(f'<path d="{chamfer(x, y, cell, cell, 3)}" '
                         f'fill="{LEVELS[d["contributionLevel"]]}">{tip}</path>')

    # weekly totals as a line, columns aligned with the grid
    totals = [sum(d["contributionCount"] for d in wk["contributionDays"])
              for wk in weeks]
    top = max(totals) or 1
    pts = [(gx + i * step + cell / 2, sy + sh - t / top * sh)
           for i, t in enumerate(totals)]
    line = " ".join(f"{x:.1f},{y:.1f}" for x, y in pts)
    area = f"{pts[0][0]:.1f},{sy + sh} {line} {pts[-1][0]:.1f},{sy + sh}"
    parts.append(f"""<defs><linearGradient id="a-area" x1="0" y1="0" x2="0" y2="1">
  <stop offset="0" stop-color="{RED}" stop-opacity=".35"/>
  <stop offset="1" stop-color="{RED}" stop-opacity="0"/>
</linearGradient></defs>
<path d="M{gx},{sy + sh + .5} H{pts[-1][0] + cell / 2}" stroke="{EDGE}"/>
<polygon points="{area}" fill="url(#a-area)"/>
<polyline points="{line}" fill="none" stroke="{RED}" stroke-width="1.5"
          stroke-linejoin="round"/>
<path d="M{x0},{ry - 16} H{W - 48}" stroke="{EDGE}"/>""")

    seg = (W - 48 - x0) / len(stats)
    for i, (value, name) in enumerate(stats):
        x = x0 + i * seg
        parts.append(
            f'<text x="{x}" y="{ry + 30}" font-family="JB-XB" font-size="30" '
            f'fill="{TEXT}">{value}</text>' + label(x, ry + 52, name, RED, 10))
    parts.append(label(W - 48, h - 24, updated, DIM, 9, "end"))

    body = panel(h, 18, "a", .6) + "\n" + "\n".join(parts)
    return svg(h, style, body,
               f"GitHub activity: {cal['totalContributions']} contributions "
               f"in the last 12 months")


def main():
    ASSETS.mkdir(exist_ok=True)
    (ASSETS / "header.svg").write_text(header())
    (ASSETS / "stack.svg").write_text(stack())
    token = os.environ.get("GH_TOKEN") or os.environ.get("GITHUB_TOKEN")
    if token:
        today = dt.datetime.now(dt.timezone.utc).date()
        (ASSETS / "activity.svg").write_text(activity(fetch(token), today))
    else:
        print("no GH_TOKEN: activity.svg left as it is")


if __name__ == "__main__":
    main()
