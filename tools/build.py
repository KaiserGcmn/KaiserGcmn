#!/usr/bin/env python3
"""Build the profile README cards.

    python tools/build.py            # header only without a token
    GH_TOKEN=... python tools/build.py

header.svg comes from the settings below. activity.svg is drawn from the
GitHub contribution calendar and is rebuilt every day by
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
NAME = "Kaiser"
ROLE = "Computer engineering student"
LANGUAGES = ["C++", "C#", "Python", "Rust"]

# ------------------------------------------------------------- palette
BG = "#000000"
BORDER = "#21262d"
TEXT = "#e6edf3"
STEEL = "#a9bbc5"
DIM = "#6f7e87"
RED = "#ff4050"
LEVELS = {"NONE": "#161b22", "FIRST_QUARTILE": "#5a1620",
          "SECOND_QUARTILE": "#8e1f2c", "THIRD_QUARTILE": "#c92e3e",
          "FOURTH_QUARTILE": RED}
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


def fonts(bold, medium):
    return (font_face("JB-B", "JetBrainsMono-Bold.ttf", bold)
            + font_face("JB-M", "JetBrainsMono-Medium.ttf", medium)
            + "text{font-variant-ligatures:none}")


def text(x, y, s, size, color, weight="JB-M", anchor="start"):
    return (f'<text x="{x}" y="{y}" font-family="{weight}" '
            f'font-size="{size}" fill="{color}" text-anchor="{anchor}">'
            f'{s}</text>')


def card(h, style, body, title):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" '
            f'height="{h}" viewBox="0 0 {W} {h}" role="img" '
            f'aria-label="{title}">\n<title>{title}</title>\n'
            f'<style>{style}</style>\n'
            f'<rect x=".5" y=".5" width="{W - 1}" height="{h - 1}" rx="10" '
            f'fill="{BG}" stroke="{BORDER}"/>\n{body}\n</svg>\n')


# ------------------------------------------------------------- header
def header():
    h, x = 132, 40
    langs = []
    lx = W - x
    for i, lang in enumerate(reversed(LANGUAGES)):
        langs.append(text(lx, 74, lang, 15, STEEL, anchor="end"))
        lx -= len(lang) * 15 * .6
        if i < len(LANGUAGES) - 1:
            lx -= 14
            langs.append(f'<circle cx="{lx}" cy="69" r="2" fill="{RED}"/>')
            lx -= 14
    style = fonts(NAME, ROLE + "".join(LANGUAGES))
    body = (text(x, 64, NAME, 34, TEXT, "JB-B") + "\n"
            + text(x, 96, ROLE, 15, STEEL) + "\n" + "\n".join(langs))
    return card(h, style, body,
                f"{NAME}, {ROLE}. Languages: {', '.join(LANGUAGES)}")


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


def days_label(n):
    return f"{n} day" if n == 1 else f"{n} days"


def activity(coll):
    cal = coll["contributionCalendar"]
    weeks = cal["weeks"]
    days = [d for wk in weeks for d in wk["contributionDays"]]
    current, longest = streaks(days)

    x0 = 40
    gx, gy, cell, step = 80, 92, 12, 15
    ry = gy + 7 * step + 26
    h = ry + 76

    stats = [(f"{cal['totalContributions']:,}", "contributions"),
             (f"{coll['totalCommitContributions']:,}", "commits"),
             (days_label(current), "current streak"),
             (days_label(longest), "longest streak")]
    months, last_x = [], -99
    for i, wk in enumerate(weeks):
        first = dt.date.fromisoformat(wk["contributionDays"][0]["date"])
        x = gx + i * step
        if first.day <= 7 and x - last_x > 36:
            months.append((x, first.strftime("%b")))
            last_x = x

    bold = "Activity" + "".join(v for v, _ in stats)
    medium = ("last 12 months" + "LessMore" + "MonWedFri"
              + "".join(m for _, m in months) + "".join(l for _, l in stats))
    parts = [text(x0, 48, "Activity", 16, TEXT, "JB-B"),
             text(x0 + 92, 48, "last 12 months", 13, DIM)]

    lx = W - x0 - 32 - 5 * 15
    parts.append(text(lx - 8, 48, "Less", 11, DIM, anchor="end"))
    for i, colour in enumerate(LEVELS.values()):
        parts.append(f'<rect x="{lx + i * 15}" y="38" width="11" height="11" '
                     f'rx="2" fill="{colour}"/>')
    parts.append(text(lx + 5 * 15 + 4, 48, "More", 11, DIM))

    for x, m in months:
        parts.append(text(x, gy - 10, m, 11, DIM))
    for r, wd in ((1, "Mon"), (3, "Wed"), (5, "Fri")):
        parts.append(text(x0, gy + r * step + 10, wd, 11, DIM))

    for i, wk in enumerate(weeks):
        for d in wk["contributionDays"]:
            r = dt.date.fromisoformat(d["date"]).isoweekday() % 7  # Sun=0
            parts.append(
                f'<rect x="{gx + i * step}" y="{gy + r * step}" '
                f'width="{cell}" height="{cell}" rx="2" '
                f'fill="{LEVELS[d["contributionLevel"]]}">'
                f'<title>{d["date"]}: {d["contributionCount"]}</title></rect>')

    parts.append(f'<path d="M{x0},{ry - 2} H{W - x0}" stroke="{BORDER}"/>')
    seg = (W - 2 * x0) / len(stats)
    for i, (value, name) in enumerate(stats):
        x = x0 + i * seg
        parts.append(text(x, ry + 32, value, 20, TEXT, "JB-B")
                     + text(x, ry + 52, name, 12, STEEL))

    style = fonts(bold, medium)
    return card(h, style, "\n".join(parts),
                f"GitHub activity: {cal['totalContributions']} contributions "
                f"in the last 12 months")


def main():
    ASSETS.mkdir(exist_ok=True)
    (ASSETS / "header.svg").write_text(header())
    token = os.environ.get("GH_TOKEN") or os.environ.get("GITHUB_TOKEN")
    if token:
        (ASSETS / "activity.svg").write_text(activity(fetch(token)))
    else:
        print("no GH_TOKEN: activity.svg left as it is")


if __name__ == "__main__":
    main()
