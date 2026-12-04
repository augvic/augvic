"""Builds assets/profile.svg: the whole animated, space-themed profile README
as one continuous SVG (no gaps between sections).

    python3 assets/generate.py

GitHub data (contributions, streaks, languages, commits) is fetched at build
time and cached in assets/stats.json; if the network fails the cache is used.
A GitHub Action (.github/workflows/profile.yml) re-runs this daily.
Set GITHUB_TOKEN to raise the API rate limit.
"""
import base64
import datetime as dt
import json
import math
import os
import random
import re
import urllib.request
from collections import Counter
from dataclasses import dataclass
from pathlib import Path

USER = "augvic"
OUT = Path(__file__).parent
W = 1200          # canvas width
M = 16            # panel inset from the canvas edge

NAVY = "#0D1028"
BLUE = "#2E5BFF"
VIOLET = "#8A2BE2"
MAGENTA = "#D61FF0"
PINK = "#FF2D6F"
SOFT = "#C9CCFF"
MUTED = "#8B90C8"
LIGHTBLUE = "#7FA0FF"

# categorical palette for the languages bar (validated: dark surface #0D1028)
LANG_COLORS = ["#4F7BFF", "#C98A2A", "#B05CFF", "#24B3A0", "#F03CC8", "#FF5A5F"]
# sequential (one hue, dim -> bright on dark) for the contribution star map
STAR_LEVELS = [("#2A2F5C", 1.8), ("#5E1F70", 3.4), ("#9425B0", 4.8), ("#D61FF0", 6.2), ("#F08CFF", 7.6)]

SANS = "'Segoe UI', Ubuntu, 'Helvetica Neue', Arial, sans-serif"
MONO = "'JetBrains Mono', 'Fira Code', Consolas, 'DejaVu Sans Mono', monospace"

BASE_CSS = """
  .tw { animation: tw 3s ease-in-out infinite; }
  @keyframes tw { 0%,100% { opacity: .15 } 50% { opacity: 1 } }
  .fade { animation: fade 1.4s ease-out both; }
  @keyframes fade { from { opacity: 0; transform: translateY(12px) } to { opacity: 1; transform: none } }
  .blink { animation: blink 1.1s steps(1) infinite; }
  @keyframes blink { 50% { opacity: 0 } }
"""


def esc(s: str) -> str:
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


@dataclass
class Section:
    h: int
    defs: str
    css: str
    body: str


# --------------------------------------------------------------------------- #
# GitHub data
# --------------------------------------------------------------------------- #
def _get(url, accept="application/vnd.github+json"):
    headers = {"User-Agent": "profile-readme-generator", "Accept": accept}
    token = os.environ.get("GITHUB_TOKEN")
    if token and "api.github.com" in url:
        headers["Authorization"] = f"Bearer {token}"
    with urllib.request.urlopen(urllib.request.Request(url, headers=headers), timeout=30) as r:
        return r.read().decode()


def _fetch_stats():
    html = _get(f"https://github.com/users/{USER}/contributions", accept="text/html")
    tips = {}
    for tid, text in re.findall(r'<tool-tip[^>]*\bfor="([^"]+)"[^>]*>([^<]*)</tool-tip>', html):
        m = re.match(r"\s*(\d[\d,]*)", text)
        tips[tid] = int(m.group(1).replace(",", "")) if m else 0
    days = []
    for td in re.findall(r"<td[^>]*ContributionCalendar-day[^>]*>", html):
        date = re.search(r'data-date="([\d-]+)"', td)
        cid = re.search(r'\bid="([^"]+)"', td)
        lvl = re.search(r'data-level="(\d)"', td)
        if date and cid:
            days.append({"date": date.group(1), "count": tips.get(cid.group(1), 0), "level": int(lvl.group(1)) if lvl else 0})
    days.sort(key=lambda d: d["date"])
    if len(days) < 300:
        raise RuntimeError(f"contribution calendar looks wrong ({len(days)} days)")

    user = json.loads(_get(f"https://api.github.com/users/{USER}"))
    repos = json.loads(_get(f"https://api.github.com/users/{USER}/repos?per_page=100&type=owner"))
    langs, stars = Counter(), 0
    for r in repos:
        if r.get("fork"):
            continue
        stars += r.get("stargazers_count", 0)
        langs.update(json.loads(_get(r["languages_url"])))
    commits = json.loads(_get(f"https://api.github.com/search/commits?q=author:{USER}&per_page=1"))["total_count"]
    prs = json.loads(_get(f"https://api.github.com/search/issues?q=author:{USER}+type:pr&per_page=1"))["total_count"]
    return {
        "updated": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d"),
        "days": days,
        "public_repos": user.get("public_repos", 0),
        "followers": user.get("followers", 0),
        "stars": stars,
        "commits": commits,
        "prs": prs,
        "languages": dict(langs.most_common()),
    }


def load_stats():
    cache = OUT / "stats.json"
    try:
        data = _fetch_stats()
        cache.write_text(json.dumps(data, indent=1))
    except Exception as e:  # offline / rate limited: fall back to last good data
        print(f"warning: using cached stats ({e})")
        data = json.loads(cache.read_text())
    counts = [d["count"] for d in data["days"]]
    longest = run = 0
    for c in counts:
        run = run + 1 if c else 0
        longest = max(longest, run)
    current, i = 0, len(counts) - 1
    if i >= 0 and counts[i] == 0:  # today without contributions doesn't break the streak yet
        i -= 1
    while i >= 0 and counts[i]:
        current += 1
        i -= 1
    data.update(total=sum(counts), longest=longest, current=current)
    return data


# --------------------------------------------------------------------------- #
# shared pieces
# --------------------------------------------------------------------------- #
def stars(n, w, h, seed, y0=0, colors=("#FFFFFF", "#FFFFFF", "#C9CCFF", "#9DB2FF", "#F3B6FF")):
    rnd = random.Random(seed)
    out = []
    for _ in range(n):
        x, y = rnd.uniform(0, w), y0 + rnd.uniform(0, h)
        r = rnd.choice([0.5, 0.6, 0.8, 1.0, 1.5])
        out.append(
            f'<circle class="tw" cx="{x:.1f}" cy="{y:.1f}" r="{r}" fill="{rnd.choice(colors)}" '
            f'style="animation-delay:{rnd.uniform(-6, 0):.2f}s;animation-duration:{rnd.uniform(2, 6):.2f}s"/>'
        )
    for _ in range(max(3, n // 40)):
        x, y = rnd.uniform(20, w - 20), y0 + rnd.uniform(20, h - 20)
        out.append(
            f'<g class="tw" style="animation-delay:{rnd.uniform(-5, 0):.2f}s;animation-duration:4s" opacity=".9">'
            f'<path d="M{x:.1f} {y-7:.1f} L{x+1:.1f} {y-1:.1f} L{x+7:.1f} {y:.1f} L{x+1:.1f} {y+1:.1f} '
            f'L{x:.1f} {y+7:.1f} L{x-1:.1f} {y+1:.1f} L{x-7:.1f} {y:.1f} L{x-1:.1f} {y-1:.1f}Z" fill="#FFFFFF"/>'
            f'<circle cx="{x:.1f}" cy="{y:.1f}" r="2.5" fill="{MAGENTA}" opacity=".5"/></g>'
        )
    return "\n".join(out)


def common_defs():
    return f"""
    <linearGradient id="brand" x1="0" y1="0" x2="1" y2="0">
      <stop offset="0" stop-color="{BLUE}"/><stop offset=".5" stop-color="{MAGENTA}"/><stop offset="1" stop-color="{PINK}"/>
    </linearGradient>
    <linearGradient id="glass" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0" stop-color="#141A45" stop-opacity=".72"/><stop offset="1" stop-color="#0A0B24" stop-opacity=".72"/>
    </linearGradient>
    <filter id="glow" x="-50%" y="-50%" width="200%" height="200%">
      <feGaussianBlur stdDeviation="6" result="b"/>
      <feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge>
    </filter>
    """


def panel(h):
    """Translucent glass panel with a gradient border, inset from the canvas edge."""
    return (
        f'<rect x="{M}" y="1" width="{W-2*M}" height="{h-2}" rx="20" fill="url(#glass)"/>'
        f'<rect x="{M}" y="1" width="{W-2*M}" height="{h-2}" rx="20" stroke="url(#brand)" stroke-opacity=".45" stroke-width="1.5"/>'
    )


def panel_clip(h):
    return f'<clipPath id="panel"><rect x="{M}" y="1" width="{W-2*M}" height="{h-2}" rx="20"/></clipPath>'


def shooting_stars(specs):
    """specs: list of (x, y, delay, dur, len) -> (defs, css, elements)"""
    css, els = [], []
    for i, (x, y, delay, dur, ln) in enumerate(specs):
        css.append(
            f".ss{i} {{ animation: ss{i} {dur}s linear {delay}s infinite; opacity: 0 }}"
            f"@keyframes ss{i} {{ 0% {{ opacity:0; transform: translate(0,0) }} 3% {{ opacity:1 }}"
            f" 12% {{ opacity:0; transform: translate(-{ln*2}px,{ln}px) }} 100% {{ opacity:0; transform: translate(-{ln*2}px,{ln}px) }} }}"
        )
        els.append(
            f'<g class="ss{i}"><line x1="{x}" y1="{y}" x2="{x+90}" y2="{y-45}" stroke="url(#shoot)" stroke-width="2" stroke-linecap="round"/>'
            f'<circle cx="{x}" cy="{y}" r="2" fill="#FFFFFF"/></g>'
        )
    defs = (
        '<linearGradient id="shoot" x1="0" y1="0" x2="1" y2="0">'
        '<stop offset="0" stop-color="#FFFFFF"/><stop offset=".3" stop-color="#F3B6FF" stop-opacity=".8"/>'
        f'<stop offset="1" stop-color="{MAGENTA}" stop-opacity="0"/></linearGradient>'
    )
    return defs, "\n".join(css), "\n".join(els)


def typing_clip(cid, x, y, n, ch, t0, period, step=0.065, hold=None, erase=0.018):
    """clipPath whose width types n chars starting at t0, holds, erases; loops every `period`."""
    hold = hold if hold is not None else period * 0.0
    pts = [(0.0, 0.0), (t0, 0.0)]
    t = t0
    for k in range(1, n + 1):
        t += step
        pts.append((t, k * ch))
    t = max(t + 0.01, hold)
    pts.append((t, n * ch))
    for k in range(n - 1, -1, -1):
        t += erase
        pts.append((t, k * ch))
    pts.append((period, 0.0))
    dedup = {}
    for tt, v in pts:
        dedup[round(tt / period, 4)] = v
    keys = sorted(dedup)
    if keys[0] != 0:
        keys.insert(0, 0.0)
        dedup[0.0] = 0.0
    kt = ";".join(f"{k:.4f}" for k in keys)
    vals = ";".join(f"{dedup[k]:.1f}" for k in keys)
    return (
        f'<clipPath id="{cid}"><rect x="{x-1}" y="{y-24}" height="34" width="0">'
        f'<animate attributeName="width" dur="{period}s" repeatCount="indefinite" calcMode="discrete" keyTimes="{kt}" values="{vals}"/>'
        f"</rect></clipPath>"
    )


# --------------------------------------------------------------------------- #
# header
# --------------------------------------------------------------------------- #
def galaxy(cx, cy, seed=7):
    rnd = random.Random(seed)
    pts = []
    for arm in range(2):
        base = arm * math.pi
        for i in range(340):
            t = i / 340 * 3.2 * math.pi
            r = 6 + 15 * t
            a = base + t + rnd.gauss(0, 0.18)
            rr = r + rnd.gauss(0, 5 + r * 0.06)
            k = min(1, r / 150)
            col = [SOFT, "#9DB2FF", BLUE, VIOLET, MAGENTA, PINK][min(5, int(k * 6))]
            size = rnd.choice([0.8, 1.0, 1.3, 1.7]) * (1.8 - k * 0.6)
            pts.append(f'<circle cx="{rr*math.cos(a):.1f}" cy="{rr*math.sin(a):.1f}" r="{size:.2f}" fill="{col}" opacity="{1 - k*0.35:.2f}"/>')
    for _ in range(160):
        r, a = abs(rnd.gauss(0, 55)), rnd.uniform(0, 2 * math.pi)
        pts.append(f'<circle cx="{r*math.cos(a):.1f}" cy="{r*math.sin(a):.1f}" r=".6" fill="#FFFFFF" opacity="{rnd.uniform(.2,.7):.2f}"/>')
    return f"""
  <g transform="translate({cx} {cy}) rotate(-22) scale(1 .48)">
    <ellipse rx="180" ry="180" fill="url(#galHalo)"/>
    <g>
      <animateTransform attributeName="transform" type="rotate" from="0" to="-360" dur="90s" repeatCount="indefinite"/>
      {''.join(pts)}
    </g>
    <circle r="26" fill="url(#galCore)"><animate attributeName="r" values="24;30;24" dur="5s" repeatCount="indefinite"/></circle>
  </g>"""


def ringed_planet(cx, cy, r, gid, tilt=-18):
    rx, ry = r * 1.9, r * 0.42
    return f"""
  <g>
    <animateTransform attributeName="transform" type="translate" values="0 0;0 -8;0 0" dur="7s" repeatCount="indefinite"/>
    <circle cx="{cx}" cy="{cy}" r="{r*1.7}" fill="url(#{gid}Halo)"/>
    <g transform="rotate({tilt} {cx} {cy})"><path d="M{cx-rx} {cy} A{rx} {ry} 0 0 1 {cx+rx} {cy}" stroke="url(#{gid}Ring)" stroke-width="5" opacity=".55"/></g>
    <circle cx="{cx}" cy="{cy}" r="{r}" fill="url(#{gid}Body)"/>
    <circle cx="{cx}" cy="{cy}" r="{r}" fill="url(#{gid}Shade)"/>
    <g opacity=".35" clip-path="url(#{gid}Clip)">
      <path d="M{cx-r} {cy-r*.35} Q{cx} {cy-r*.5} {cx+r} {cy-r*.3}" stroke="#FFFFFF" stroke-width="3" opacity=".35"/>
      <path d="M{cx-r} {cy+r*.15} Q{cx} {cy} {cx+r} {cy+r*.2}" stroke="{PINK}" stroke-width="5" opacity=".5"/>
      <path d="M{cx-r} {cy+r*.5} Q{cx} {cy+r*.4} {cx+r} {cy+r*.55}" stroke="#FFFFFF" stroke-width="2" opacity=".3"/>
    </g>
    <g transform="rotate({tilt} {cx} {cy})">
      <path d="M{cx-rx} {cy} A{rx} {ry} 0 0 0 {cx+rx} {cy}" stroke="url(#{gid}Ring)" stroke-width="5"/>
      <path d="M{cx-rx*1.12} {cy} A{rx*1.12} {ry*1.12} 0 0 0 {cx+rx*1.12} {cy}" stroke="url(#{gid}Ring)" stroke-width="1.5" opacity=".6"/>
    </g>
  </g>"""


def ringed_planet_defs(gid, cx, cy, r, c1, c2):
    return f"""
    <radialGradient id="{gid}Body" cx=".35" cy=".3" r=".8"><stop offset="0" stop-color="{c1}"/><stop offset=".6" stop-color="{c2}"/><stop offset="1" stop-color="#14062E"/></radialGradient>
    <radialGradient id="{gid}Shade" cx=".25" cy=".2" r="1"><stop offset=".55" stop-color="#000" stop-opacity="0"/><stop offset="1" stop-color="#000" stop-opacity=".65"/></radialGradient>
    <radialGradient id="{gid}Halo"><stop offset=".55" stop-color="{c2}" stop-opacity=".45"/><stop offset="1" stop-color="{c2}" stop-opacity="0"/></radialGradient>
    <linearGradient id="{gid}Ring" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="{BLUE}" stop-opacity=".2"/><stop offset=".5" stop-color="{MAGENTA}"/><stop offset="1" stop-color="{PINK}" stop-opacity=".2"/></linearGradient>
    <clipPath id="{gid}Clip"><circle cx="{cx}" cy="{cy}" r="{r}"/></clipPath>
    """


def header():
    H = 500
    sdefs, scss, sels = shooting_stars([(900, 60, 1, 7, 260), (520, 40, 4, 9, 300), (1150, 150, 6.5, 11, 220)])
    defs = sdefs + ringed_planet_defs("pl", 150, 330, 54, "#6F8BFF", VIOLET) + f"""
    <radialGradient id="galCore"><stop offset="0" stop-color="#FFFFFF"/><stop offset=".3" stop-color="#F3B6FF"/><stop offset=".7" stop-color="{MAGENTA}" stop-opacity=".5"/><stop offset="1" stop-color="{MAGENTA}" stop-opacity="0"/></radialGradient>
    <radialGradient id="galHalo"><stop offset="0" stop-color="{VIOLET}" stop-opacity=".45"/><stop offset=".6" stop-color="{BLUE}" stop-opacity=".12"/><stop offset="1" stop-color="{BLUE}" stop-opacity="0"/></radialGradient>
    <linearGradient id="nameGrad" gradientUnits="userSpaceOnUse" x1="0" y1="0" x2="1200" y2="0" spreadMethod="reflect">
      <stop offset="0" stop-color="{LIGHTBLUE}"/><stop offset=".33" stop-color="{MAGENTA}"/><stop offset=".66" stop-color="{PINK}"/><stop offset="1" stop-color="{LIGHTBLUE}"/>
      <animateTransform attributeName="gradientTransform" type="translate" values="0 0;1200 0" dur="8s" repeatCount="indefinite"/>
    </linearGradient>
    <radialGradient id="moon" cx=".3" cy=".3"><stop offset="0" stop-color="#FFFFFF"/><stop offset="1" stop-color="{MUTED}"/></radialGradient>
    <radialGradient id="redPl" cx=".3" cy=".3"><stop offset="0" stop-color="#FF8FB1"/><stop offset=".7" stop-color="{PINK}"/><stop offset="1" stop-color="#5A0A2A"/></radialGradient>
    """
    # rotating typed tagline
    lines = [
        "Initializing launch sequence...",
        "Automating processes · reducing manual work",
        "Python · TypeScript · Electron · Django",
        "Terminal-first workflow on Arch Linux",
    ]
    CH, slot = 10.2, 5.0
    period = slot * len(lines)
    width = (max(map(len, lines)) + 2) * CH
    tx = 600 - width / 2
    ty = 346
    typed = []
    for i, line in enumerate(lines):
        t0 = i * slot
        defs += typing_clip(f"ty{i}", tx + 2 * CH, ty, len(line), CH, t0, period, hold=t0 + slot - 1.2)
        typed.append(f'<text x="{tx + 2*CH:.1f}" y="{ty}" clip-path="url(#ty{i})" fill="{SOFT}">{esc(line)}</text>')

    # badges (shields-style pills)
    badges = [("SOFTWARE ENGINEERING", "STUDENT", BLUE), ("AUTOMATION", "ENTHUSIAST", VIOLET), ("ARCH LINUX", "BTW", MAGENTA), ("CORE", "PYTHON", PINK)]
    bw = [(len(a) * 8.4 + 26, len(b) * 8.4 + 26) for a, b, _ in badges]
    total = sum(a + b for a, b in bw) + 14 * (len(badges) - 1)
    bx, by = 600 - total / 2, 392
    pills = []
    for (a, b, col), (wa, wb) in zip(badges, bw):
        pills.append(
            f'<g class="fade b"><rect x="{bx:.1f}" y="{by}" width="{wa+wb:.1f}" height="30" rx="6" fill="{NAVY}" stroke="{col}" stroke-opacity=".8"/>'
            f'<path d="M{bx+wa:.1f} {by} H{bx+wa+wb-6:.1f} Q{bx+wa+wb:.1f} {by} {bx+wa+wb:.1f} {by+6} V{by+24} Q{bx+wa+wb:.1f} {by+30} {bx+wa+wb-6:.1f} {by+30} H{bx+wa:.1f}Z" fill="{col}"/>'
            f'<text x="{bx+wa/2:.1f}" y="{by+20}" text-anchor="middle" fill="{SOFT}">{esc(a)}</text>'
            f'<text x="{bx+wa+wb/2:.1f}" y="{by+20}" text-anchor="middle" fill="#FFFFFF" font-weight="700">{esc(b)}</text></g>'
        )
        bx += wa + wb + 14

    css = scss + """
  .t1 { animation-delay: .1s } .t2 { animation-delay: .5s } .t3 { animation-delay: .9s } .t4 { animation-delay: 1.3s } .b { animation-delay: 1.6s }
  .line { stroke-dasharray: 520; stroke-dashoffset: 520; animation: draw 2s ease-out 1.1s forwards; }
  @keyframes draw { to { stroke-dashoffset: 0 } }
"""
    body = f"""
  {sels}
  {galaxy(1030, 200)}
  {ringed_planet(150, 330, 54, "pl")}
  <g>
    <animateTransform attributeName="transform" type="translate" values="0 0;0 -8;0 0" dur="7s" repeatCount="indefinite"/>
    <circle r="9" fill="url(#moon)"><animateMotion dur="12s" repeatCount="indefinite" path="M50 330 A100 30 0 1 0 250 330 A100 30 0 1 0 50 330"/></circle>
  </g>
  <g filter="url(#glow)"><circle cx="95" cy="80" r="15" fill="url(#redPl)"><animate attributeName="cy" values="80;72;80" dur="9s" repeatCount="indefinite"/></circle></g>
  <g opacity=".85">
    <animateMotion dur="26s" repeatCount="indefinite" path="M-40 470 C 300 380, 700 480, 1240 420"/>
    <rect x="-3" y="-3" width="6" height="6" fill="#FFFFFF"/>
    <rect x="-16" y="-2" width="10" height="4" fill="{BLUE}"/><rect x="6" y="-2" width="10" height="4" fill="{BLUE}"/>
    <circle r="1.6" cx="0" cy="-6" fill="{PINK}" class="blink"/>
  </g>
  <g text-anchor="middle">
    <text class="fade t1" x="600" y="140" font-family="{MONO}" font-size="15" letter-spacing="5" fill="{MUTED}">◉  MISSION CONTROL  ·  PROFILE  ·  EARTH / BRAZIL</text>
    <g filter="url(#glow)"><text class="fade t2" x="600" y="222" font-family="{SANS}" font-size="70" font-weight="800" letter-spacing="5" fill="url(#nameGrad)">AUGUSTO VICELI</text></g>
    <path class="line" d="M340 252 H860" stroke="url(#brand)" stroke-width="2" stroke-linecap="round"/>
    <text class="fade t3" x="600" y="294" font-family="{SANS}" font-size="20" fill="{SOFT}" letter-spacing="1.2">Software Engineering Student  <tspan fill="{MAGENTA}">✦</tspan>  Automation Enthusiast  <tspan fill="{MAGENTA}">✦</tspan>  Arch Linux User</text>
  </g>
  <g class="fade t4" font-family="{MONO}" font-size="17">
    <text x="{tx:.1f}" y="{ty}" fill="{PINK}">❯</text>
    {''.join(typed)}
  </g>
  <g font-family="{MONO}" font-size="13" letter-spacing="1">{''.join(pills)}</g>
"""
    return Section(H, defs, css, body)


# --------------------------------------------------------------------------- #
# section titles
# --------------------------------------------------------------------------- #
def section_title(num, title, subtitle):
    H = 100
    defs = f"""
    <linearGradient id="tg" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="{LIGHTBLUE}"/><stop offset=".55" stop-color="{MAGENTA}"/><stop offset="1" stop-color="{PINK}"/></linearGradient>
    <linearGradient id="tl" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="{MAGENTA}" stop-opacity=".9"/><stop offset="1" stop-color="{BLUE}" stop-opacity="0"/></linearGradient>
    <radialGradient id="tp" cx=".3" cy=".3"><stop offset="0" stop-color="#9DB2FF"/><stop offset=".7" stop-color="{VIOLET}"/><stop offset="1" stop-color="#2A0F5C"/></radialGradient>
    """
    tw = len(title) * 22.5 + 120
    css = """
  .line { stroke-dasharray: 1200; stroke-dashoffset: 1200; animation: draw 2.4s ease-out .3s forwards; }
  @keyframes draw { to { stroke-dashoffset: 0 } }
"""
    body = f"""
  <g transform="translate({M+30} 54)">
    <ellipse rx="27" ry="8" stroke="{MAGENTA}" stroke-opacity=".45" transform="rotate(-20)"/>
    <circle r="14" fill="url(#tp)"/>
    <circle r="4" fill="{PINK}"><animateMotion dur="4s" repeatCount="indefinite" path="M-27 0 A27 8 0 1 0 27 0 A27 8 0 1 0 -27 0"/></circle>
  </g>
  <text class="fade" x="{M+76}" y="45" font-family="{MONO}" font-size="15" letter-spacing="4" fill="#A979FF">{num}  ·  {esc(subtitle.upper())}</text>
  <text class="fade" x="{M+74}" y="80" font-family="{SANS}" font-size="34" font-weight="800" letter-spacing="1" fill="url(#tg)">{esc(title)}</text>
  <path class="line" d="M{tw+M} 68 H{W-M-10}" stroke="url(#tl)" stroke-width="1.5"/>
"""
    return Section(H, defs, css, body)


# --------------------------------------------------------------------------- #
# about: terminal with typing animation
# --------------------------------------------------------------------------- #
def terminal():
    CH, LH, top = 10.2, 34, 96
    lines = [
        ("cmd", "whoami"),
        ("out", [("Augusto Viceli", "#FFFFFF"), (" — Software Engineering student & automation enthusiast", SOFT)]),
        ("cmd", "cat ./mission.txt"),
        ("out", [("Build solutions that ", SOFT), ("automate processes", MAGENTA), (", ", SOFT), ("reduce manual work", PINK), (" and ", SOFT), ("improve efficiency", LIGHTBLUE), (".", SOFT)]),
        ("cmd", "cat ./interests.txt"),
        ("out", [("Linux", LIGHTBLUE), ("  ·  ", MUTED), ("CLI tools", MAGENTA), ("  ·  ", MUTED), ("clean, practical software design", PINK)]),
        ("cmd", "fastfetch --short"),
        ("out", [("OS ", MUTED), ("Arch Linux x86_64", "#FFFFFF"), ("    Shell ", MUTED), ("bash", "#FFFFFF"), ("    Editor ", MUTED), ("Neovim", "#FFFFFF"), ("    Lang ", MUTED), ("Python", "#FFFFFF")]),
        ("cursor", ""),
    ]
    H = top + LH * len(lines) + 20
    prompt = [("augusto", MAGENTA), ("@", MUTED), ("arch", LIGHTBLUE), (" ~ ", SOFT), ("❯ ", PINK)]
    plen = sum(len(t) for t, _ in prompt)
    x0 = M + 32
    t = 0.6
    clips, rows = [], []
    p = "".join(f'<tspan fill="{c}">{esc(s)}</tspan>' for s, c in prompt)
    for i, (kind, content) in enumerate(lines):
        y = top + i * LH
        show = f'<set attributeName="opacity" to="1" begin="{t:.2f}s" fill="freeze"/>'
        if kind == "cmd":
            n, cx, step = len(content), x0 + plen * CH, 0.07
            vals = ";".join(f"{k*CH:.1f}" for k in range(n + 1))
            kt = ";".join(f"{k/n:.4f}" for k in range(n + 1))
            clips.append(
                f'<clipPath id="c{i}"><rect x="{cx-1}" y="{y-24}" height="34" width="0">'
                f'<animate attributeName="width" begin="{t+0.35:.2f}s" dur="{n*step:.2f}s" values="{vals}" keyTimes="{kt}" calcMode="discrete" fill="freeze"/></rect></clipPath>'
            )
            rows.append(f'<g opacity="0">{show}<text x="{x0}" y="{y}">{p}</text><text x="{cx:.1f}" y="{y}" fill="#FFFFFF" clip-path="url(#c{i})">{esc(content)}</text></g>')
            t += 0.35 + n * step + 0.35
        elif kind == "cursor":
            cx = x0 + plen * CH
            rows.append(f'<g opacity="0">{show}<text x="{x0}" y="{y}">{p}</text><rect class="blink" x="{cx+2:.1f}" y="{y-17}" width="10" height="21" fill="{PINK}"/></g>')
        else:
            spans = "".join(f'<tspan fill="{c}">{esc(s)}</tspan>' for s, c in content)
            rows.append(f'<g opacity="0">{show}<text x="{x0}" y="{y}">{spans}</text></g>')
            t += 0.45
    defs = "".join(clips) + panel_clip(H) + (
        '<linearGradient id="scanG" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#FFFFFF" stop-opacity="0"/>'
        '<stop offset=".5" stop-color="#FFFFFF"/><stop offset="1" stop-color="#FFFFFF" stop-opacity="0"/></linearGradient>'
    )
    css = """
  .scan { animation: scan 7s linear infinite; }
  @keyframes scan { from { transform: translateY(-120px) } to { transform: translateY(520px) } }
"""
    body = f"""
  {panel(H)}
  <g clip-path="url(#panel)">
    <rect class="scan" x="0" y="0" width="{W}" height="90" fill="url(#scanG)" opacity=".05"/>
    <rect x="{M}" y="1" width="{W-2*M}" height="48" fill="#FFFFFF" fill-opacity=".03"/>
    <line x1="{M}" y1="49" x2="{W-M}" y2="49" stroke="#FFFFFF" stroke-opacity=".08"/>
    <circle cx="{M+28}" cy="25" r="6.5" fill="{PINK}"/><circle cx="{M+50}" cy="25" r="6.5" fill="{MAGENTA}"/><circle cx="{M+72}" cy="25" r="6.5" fill="{BLUE}"/>
    <text x="600" y="30" text-anchor="middle" font-family="{MONO}" font-size="14" fill="{MUTED}" letter-spacing="2">augusto@arch — ~/about — bash — 120×{len(lines)}</text>
  </g>
  <g font-family="{MONO}" font-size="17">{''.join(rows)}</g>
"""
    return Section(H, defs, css, body)


# --------------------------------------------------------------------------- #
# interests: four animated cards
# --------------------------------------------------------------------------- #
def interests():
    H = 260
    cards = [
        ("Process Automation", ["RPA, internal tools", "and workflows"], "gear", BLUE),
        ("Python", ["Scripting, data handling", "and backend logic"], "code", VIOLET),
        ("Linux & Terminal", ["CLI workflows and", "productivity tools"], "term", MAGENTA),
        ("Problem Solving", ["Real-world problems,", "solved with software"], "orbit", PINK),
    ]
    cw, gap, ch, y0 = 268, 20, 212, 24
    x0 = (W - (4 * cw + 3 * gap)) / 2

    def icon(kind, cx, cy, col):
        if kind == "gear":
            return f"""<g transform="translate({cx} {cy})">
        <circle r="22" stroke="{col}" stroke-width="9" stroke-dasharray="7 6.8"><animateTransform attributeName="transform" type="rotate" from="0" to="360" dur="8s" repeatCount="indefinite"/></circle>
        <circle r="12" fill="{NAVY}" stroke="{col}" stroke-width="3"/><circle r="4" fill="#FFFFFF"/>
        <g transform="translate(30 -20)"><circle r="11" stroke="{MAGENTA}" stroke-width="5" stroke-dasharray="4.3 4.3"><animateTransform attributeName="transform" type="rotate" from="360" to="0" dur="5s" repeatCount="indefinite"/></circle>
        <circle r="4" fill="{NAVY}" stroke="{MAGENTA}" stroke-width="2"/></g></g>"""
        if kind == "code":
            return f"""<g transform="translate({cx} {cy})" font-family="{MONO}" font-weight="700" text-anchor="middle">
        <text x="-20" y="10" font-size="34" fill="{col}">{{<animate attributeName="x" values="-20;-26;-20" dur="2.4s" repeatCount="indefinite"/></text>
        <text x="20" y="10" font-size="34" fill="{MAGENTA}">}}<animate attributeName="x" values="20;26;20" dur="2.4s" repeatCount="indefinite"/></text>
        <circle r="5" fill="#FFFFFF"><animate attributeName="r" values="3;6;3" dur="2.4s" repeatCount="indefinite"/></circle></g>"""
        if kind == "term":
            return f"""<g transform="translate({cx-30} {cy-22})">
        <rect width="60" height="44" rx="7" fill="{NAVY}" stroke="{col}" stroke-width="2.5"/>
        <path d="M11 15 L19 22 L11 29" stroke="#FFFFFF" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"/>
        <rect class="blink" x="24" y="27" width="16" height="4" fill="{PINK}"/></g>"""
        return f"""<g transform="translate({cx} {cy})">
        <ellipse rx="34" ry="12" stroke="{col}" stroke-opacity=".6" stroke-width="1.5" transform="rotate(-20)"/>
        <circle r="15" fill="url(#ip)"/>
        <circle r="5" fill="#FFFFFF"><animateMotion dur="3.5s" repeatCount="indefinite" path="M-32 11.6 A34 12 -20 1 0 32 -11.6 A34 12 -20 1 0 -32 11.6"/></circle></g>"""

    parts, cclips = [], []
    for i, (title, sub, kind, col) in enumerate(cards):
        x = x0 + i * (cw + gap)
        cclips.append(f'<clipPath id="cc{i}"><rect x="{x}" y="{y0}" width="{cw}" height="{ch}" rx="16"/></clipPath>')
        parts.append(f"""
    <g class="card" style="animation-delay:{i*0.18:.2f}s">
      <rect x="{x}" y="{y0}" width="{cw}" height="{ch}" rx="16" fill="url(#glass)" stroke="{col}" stroke-opacity=".6"/>
      <rect x="{x}" y="{y0}" width="{cw}" height="4" rx="2" fill="{col}"/>
      <g clip-path="url(#cc{i})"><rect class="shine" x="{x-200}" y="{y0}" width="120" height="{ch}" fill="url(#shine)" style="animation-delay:{i*1.2:.1f}s"/></g>
      <circle cx="{x+cw/2}" cy="{y0+68}" r="40" fill="{col}" fill-opacity=".12"/>
      {icon(kind, x+cw/2, y0+68, col)}
      <text x="{x+cw/2}" y="{y0+142}" text-anchor="middle" font-family="{SANS}" font-size="21" font-weight="700" fill="#FFFFFF">{esc(title)}</text>
      <text x="{x+cw/2}" y="{y0+170}" text-anchor="middle" font-family="{SANS}" font-size="16" fill="{SOFT}">{esc(sub[0])}</text>
      <text x="{x+cw/2}" y="{y0+192}" text-anchor="middle" font-family="{SANS}" font-size="16" fill="{SOFT}">{esc(sub[1])}</text>
    </g>""")
    defs = "".join(cclips) + f"""
    <linearGradient id="shine" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#FFFFFF" stop-opacity="0"/><stop offset=".5" stop-color="#FFFFFF" stop-opacity=".09"/><stop offset="1" stop-color="#FFFFFF" stop-opacity="0"/></linearGradient>
    <radialGradient id="ip" cx=".3" cy=".3"><stop offset="0" stop-color="#FF8FB1"/><stop offset=".7" stop-color="{PINK}"/><stop offset="1" stop-color="#5A0A2A"/></radialGradient>
    """
    css = """
  .card { animation: fade 1s ease-out both; }
  .shine { animation: shine 6s ease-in-out infinite; }
  @keyframes shine { 0% { transform: translateX(0) } 40%,100% { transform: translateX(560px) } }
"""
    return Section(H, defs, css, "".join(parts))


# --------------------------------------------------------------------------- #
# tech galaxy
# --------------------------------------------------------------------------- #
def tech_galaxy():
    H = 500
    cx, cy = 600, 235
    orbits = [
        (205, 64, 34, BLUE, ["JavaScript", "TypeScript", "HTML", "CSS"]),
        (345, 108, 50, MAGENTA, ["Electron", "Tailwind CSS", "Django", "Flask", "SQLAlchemy"]),
        (505, 160, 70, PINK, ["Pandas", "xlwings", "Selenium", "Arch Linux", "Neovim", "Git"]),
    ]

    def ell(rx, ry):
        return f"M{cx-rx} {cy} A{rx} {ry} 0 1 0 {cx+rx} {cy} A{rx} {ry} 0 1 0 {cx-rx} {cy}"

    orbit_paths, planets = [], []
    for rx, ry, dur, col, names in orbits:
        orbit_paths.append(f'<ellipse cx="{cx}" cy="{cy}" rx="{rx}" ry="{ry}" stroke="{col}" stroke-opacity=".6" stroke-width="1.5" stroke-dasharray="3 6"/>')
        for k, name in enumerate(names):
            w = len(name) * 9.6 + 46
            begin = -dur * k / len(names)
            planets.append(f"""
    <g><animateMotion dur="{dur}s" begin="{begin:.2f}s" repeatCount="indefinite" path="{ell(rx, ry)}"/>
      <g>
        <animateTransform attributeName="transform" type="scale" dur="{dur}s" begin="{begin:.2f}s" repeatCount="indefinite" values=".95;1.1;.95;.8;.95" keyTimes="0;.25;.5;.75;1" calcMode="spline" keySplines=".4 0 .6 1;.4 0 .6 1;.4 0 .6 1;.4 0 .6 1"/>
        <animate attributeName="opacity" dur="{dur}s" begin="{begin:.2f}s" repeatCount="indefinite" values=".9;1;.9;.55;.9" keyTimes="0;.25;.5;.75;1"/>
        <rect x="{-w/2:.1f}" y="-18" width="{w:.1f}" height="36" rx="18" fill="#0B0E26" fill-opacity=".92" stroke="{col}" stroke-width="1.4"/>
        <circle cx="{-w/2+17:.1f}" cy="0" r="5.5" fill="{col}"/><circle cx="{-w/2+17:.1f}" cy="0" r="9" fill="{col}" fill-opacity=".25"/>
        <text x="{-w/2+30:.1f}" y="6" font-family="{SANS}" font-size="17" font-weight="600" fill="#FFFFFF">{esc(name)}</text>
      </g></g>""")
    defs = f"""
    <radialGradient id="sun" cx=".4" cy=".35"><stop offset="0" stop-color="#FFFFFF"/><stop offset=".35" stop-color="#FFD36B"/><stop offset=".75" stop-color="#3776AB"/><stop offset="1" stop-color="#1B2E6B"/></radialGradient>
    <radialGradient id="sunHalo"><stop offset=".3" stop-color="{MAGENTA}" stop-opacity=".55"/><stop offset=".6" stop-color="{BLUE}" stop-opacity=".18"/><stop offset="1" stop-color="{BLUE}" stop-opacity="0"/></radialGradient>
    """
    css = """
  .pulse { animation: pulse 4s ease-in-out infinite; transform-origin: 600px 235px; }
  @keyframes pulse { 0%,100% { transform: scale(1); opacity: .85 } 50% { transform: scale(1.15); opacity: 1 } }
"""
    legend, lx = [], M + 28
    for name, col in [("Languages", BLUE), ("Frameworks & Libraries", MAGENTA), ("Data · Automation · Environment", PINK)]:
        legend.append(f'<circle cx="{lx+6}" cy="{H-30}" r="5" fill="{col}"/><text x="{lx+18}" y="{H-25}" font-family="{MONO}" font-size="14" fill="{SOFT}">{esc(name)}</text>')
        lx += len(name) * 8.6 + 50
    body = f"""
  {panel(H)}
  {''.join(orbit_paths)}
  <circle class="pulse" cx="{cx}" cy="{cy}" r="90" fill="url(#sunHalo)"/>
  <circle cx="{cx}" cy="{cy}" r="42" fill="url(#sun)" filter="url(#glow)"/>
  <circle cx="{cx}" cy="{cy}" r="54" stroke="#FFD36B" stroke-opacity=".5" stroke-dasharray="3 7"><animateTransform attributeName="transform" type="rotate" from="0 {cx} {cy}" to="360 {cx} {cy}" dur="20s" repeatCount="indefinite"/></circle>
  <text x="{cx}" y="{cy+6}" text-anchor="middle" font-family="{SANS}" font-size="17" font-weight="800" fill="#0B0E26">Python</text>
  <text x="{cx}" y="{cy+82}" text-anchor="middle" font-family="{MONO}" font-size="12" letter-spacing="3" fill="{SOFT}" opacity=".8">CORE</text>
  {''.join(planets)}
  <text x="{W-M-28}" y="{H-25}" text-anchor="end" font-family="{MONO}" font-size="13" letter-spacing="2" fill="{MUTED}">ORBITAL VIEW · LIVE</text>
  {''.join(legend)}
"""
    return Section(H, defs, css, body)


# --------------------------------------------------------------------------- #
# mission manifest: themed stack modules with real logos
# --------------------------------------------------------------------------- #
def icon_uri(name):
    return "data:image/svg+xml;base64," + base64.b64encode((OUT / "icons" / f"{name}.svg").read_bytes()).decode()


def manifest():
    modules = [
        ("Languages", BLUE, ["py", "js", "ts", "html", "css"], "Python · JavaScript · TypeScript · HTML · CSS"),
        ("Desktop & UI", VIOLET, ["electron", "tailwind"], "Electron · Tailwind CSS"),
        ("Backend", MAGENTA, ["django", "flask", "#SQL"], "Django · Flask · SQLAlchemy"),
        ("Data", PINK, ["#pd", "#xw"], "Pandas · xlwings"),
        ("Automation", LIGHTBLUE, ["selenium", "#RPA"], "Selenium · RPA · internal tools & workflows"),
        ("Environment", "#B05CFF", ["arch", "neovim", "vscode", "bash", "git"], "Arch Linux · Neovim · VS Code · Bash · Git"),
    ]
    cols, gap, pad = 3, 18, M + 22
    cw = (W - 2 * pad - (cols - 1) * gap) / cols
    chh, y0 = 168, 26
    H = y0 + 2 * chh + gap + 26
    cards = []
    k = 0
    for i, (title, col, icons, names) in enumerate(modules):
        x = pad + (i % cols) * (cw + gap)
        y = y0 + (i // cols) * (chh + gap)
        icon_els = []
        for j, ic in enumerate(icons):
            ix, iy = x + 24 + j * 58, y + 62
            delay = -(k % 7) * 0.45
            k += 1
            if ic.startswith("#"):
                label = ic[1:]
                fs = 15 if len(label) > 2 else 19
                inner = (
                    f'<rect x="{ix}" y="{iy}" width="46" height="46" rx="10" fill="#242938"/>'
                    f'<text x="{ix+23}" y="{iy+29 if len(label) > 2 else iy+30}" text-anchor="middle" font-family="{MONO}" font-size="{fs}" font-weight="800" fill="{col}">{label}</text>'
                )
            else:
                inner = f'<image x="{ix}" y="{iy}" width="46" height="46" href="{icon_uri(ic)}"/>'
            icon_els.append(f'<g class="bob" style="animation-delay:{delay:.2f}s">{inner}</g>')
        cards.append(f"""
    <g class="card" style="animation-delay:{i*0.12:.2f}s">
      <rect x="{x:.1f}" y="{y}" width="{cw:.1f}" height="{chh}" rx="14" fill="#FFFFFF" fill-opacity=".03" stroke="{col}" stroke-opacity=".5"/>
      <rect x="{x:.1f}" y="{y+18}" width="4" height="30" rx="2" fill="{col}"/>
      <text x="{x+24:.1f}" y="{y+30}" font-family="{MONO}" font-size="12.5" letter-spacing="3" fill="{MUTED}">MODULE 0{i+1}</text>
      <text x="{x+24:.1f}" y="{y+52}" font-family="{SANS}" font-size="20" font-weight="700" fill="#FFFFFF">{esc(title)}</text>
      <circle cx="{x+cw-26:.1f}" cy="{y+28}" r="4" fill="{col}" class="tw"/>
      <circle cx="{x+cw-26:.1f}" cy="{y+28}" r="9" stroke="{col}" stroke-opacity=".4"/>
      {''.join(icon_els)}
      <text x="{x+24:.1f}" y="{y+chh-20}" font-family="{SANS}" font-size="14.5" fill="{SOFT}">{esc(names)}</text>
    </g>""")
    css = """
  .card { animation: fade 1s ease-out both; }
  .bob { animation: bob 4s ease-in-out infinite; }
  @keyframes bob { 0%,100% { transform: translateY(0) } 50% { transform: translateY(-4px) } }
"""
    return Section(H, "", css, f"{panel(H)}{''.join(cards)}")


# --------------------------------------------------------------------------- #
# telemetry: KPIs, contribution star map, languages
# --------------------------------------------------------------------------- #
def telemetry(st):
    pad = M + 28
    inner = W - 2 * pad
    body = []
    defs = ""

    # KPI tiles
    kpis = [
        ("CONTRIBUTIONS", f"{st['total']:,}", "last 12 months", BLUE),
        ("CURRENT STREAK", f"{st['current']}", "days", MAGENTA),
        ("LONGEST STREAK", f"{st['longest']}", "days · last 12 months", VIOLET),
        ("TOTAL COMMITS", f"{st['commits']:,}", "all time · public", PINK),
        ("PUBLIC REPOS", f"{st['public_repos']}", f"{st['stars']} stars · {st['prs']} PRs", LIGHTBLUE),
    ]
    tg, ty, th = 14, 30, 118
    tw = (inner - tg * (len(kpis) - 1)) / len(kpis)
    for i, (label, value, sub, col) in enumerate(kpis):
        x = pad + i * (tw + tg)
        body.append(f"""
    <g class="card" style="animation-delay:{i*0.1:.2f}s">
      <rect x="{x:.1f}" y="{ty}" width="{tw:.1f}" height="{th}" rx="14" fill="#FFFFFF" fill-opacity=".03" stroke="{col}" stroke-opacity=".45"/>
      <rect x="{x+18:.1f}" y="{ty+18}" width="22" height="3" rx="1.5" fill="{col}"/>
      <text x="{x+18:.1f}" y="{ty+42}" font-family="{MONO}" font-size="12.5" letter-spacing="2" fill="{MUTED}">{label}</text>
      <text x="{x+18:.1f}" y="{ty+86}" font-family="{SANS}" font-size="40" font-weight="800" fill="#FFFFFF">{value}</text>
      <text x="{x+18:.1f}" y="{ty+106}" font-family="{SANS}" font-size="13.5" fill="{SOFT}">{esc(sub)}</text>
    </g>""")

    # contribution star map (53 weeks x 7 days)
    days = st["days"]
    first = dt.date.fromisoformat(days[0]["date"])
    offset = (first.weekday() + 1) % 7  # GitHub weeks start on Sunday
    weeks = math.ceil((len(days) + offset) / 7)
    gx, gy0 = pad + 40, ty + th + 78
    pitch = (inner - 40) / weeks
    body.append(f'<text x="{pad}" y="{gy0-42}" font-family="{MONO}" font-size="13.5" letter-spacing="3" fill="{SOFT}">CONTRIBUTION STAR MAP · LAST 12 MONTHS</text>')
    for r, lab in [(1, "Mon"), (3, "Wed"), (5, "Fri")]:
        body.append(f'<text x="{pad}" y="{gy0 + r*pitch + 4:.1f}" font-family="{MONO}" font-size="12" fill="{MUTED}">{lab}</text>')
    last_month, last_label_x = None, -1e9
    dots = []
    peak = max(d["count"] for d in days) or 1
    for idx, d in enumerate(days):
        pos = idx + offset
        wk, wd = divmod(pos, 7)
        x, y = gx + wk * pitch + pitch / 2, gy0 + wd * pitch
        date = dt.date.fromisoformat(d["date"])
        if wd == 0 or idx == 0:
            if date.month != last_month and wk < weeks - 1:
                if last_month is not None and x - last_label_x < 3 * pitch:
                    body.pop()  # previous label too close (partial first month): drop it
                last_label_x = x
                body.append(f'<text x="{x - pitch/2:.1f}" y="{gy0-16}" font-family="{MONO}" font-size="12" fill="{MUTED}">{date.strftime("%b")}</text>')
                last_month = date.month
        lvl = d.get("level") or (0 if d["count"] == 0 else min(4, 1 + int(3 * d["count"] / peak)))
        col, rr = STAR_LEVELS[lvl]
        if lvl >= 3:
            dots.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{rr*1.9:.1f}" fill="{col}" opacity=".18"/>')
        cls = ' class="tw"' if lvl >= 3 else ""
        sty = f' style="animation-delay:-{(idx % 9) * 0.5:.1f}s;animation-duration:{3 + idx % 4}s"' if lvl >= 3 else ""
        dots.append(f'<circle{cls}{sty} cx="{x:.1f}" cy="{y:.1f}" r="{rr}" fill="{col}"/>')
    body.append("".join(dots))
    ly = gy0 + 7 * pitch + 8
    lx = W - pad - 5 * 22 - 80
    body.append(f'<text x="{lx}" y="{ly+5}" font-family="{MONO}" font-size="12" fill="{MUTED}" text-anchor="end">Less</text>')
    for i, (col, rr) in enumerate(STAR_LEVELS):
        body.append(f'<circle cx="{lx + 16 + i*22}" cy="{ly}" r="{rr}" fill="{col}"/>')
    body.append(f'<text x="{lx + 16 + 5*22}" y="{ly+5}" font-family="{MONO}" font-size="12" fill="{MUTED}">More</text>')

    # languages stacked bar
    langs = list(st["languages"].items())
    tot = sum(v for _, v in langs) or 1
    top = langs[:5]
    other = tot - sum(v for _, v in top)
    if other > 0:
        top.append(("Other", other))
    by = ly + 70
    body.append(f'<text x="{pad}" y="{by-22}" font-family="{MONO}" font-size="13.5" letter-spacing="3" fill="{SOFT}">LANGUAGES · BY CODE SIZE ACROSS PUBLIC REPOS</text>')
    defs += f'<clipPath id="bar"><rect x="{pad}" y="{by}" width="{inner}" height="16" rx="4"/></clipPath>'
    seg, bx = [], pad
    gapw = 2
    for i, (name, v) in enumerate(top):
        wseg = inner * v / tot
        seg.append(
            f'<rect x="{bx:.1f}" y="{by}" width="{max(0, wseg - gapw):.1f}" height="16" fill="{LANG_COLORS[i]}">'
            f'<animate attributeName="width" from="0" to="{max(0, wseg - gapw):.1f}" dur="1.2s" begin="{0.3 + i*0.15:.2f}s" fill="freeze"/></rect>'
        )
        bx += wseg
    body.append(f'<g clip-path="url(#bar)"><rect x="{pad}" y="{by}" width="{inner}" height="16" fill="#1A1F45"/>{"".join(seg)}</g>')
    lx, legy = pad, by + 46
    for i, (name, v) in enumerate(top):
        pct = 100 * v / tot
        body.append(
            f'<circle cx="{lx+6}" cy="{legy-5}" r="6" fill="{LANG_COLORS[i]}"/>'
            f'<text x="{lx+18}" y="{legy}" font-family="{SANS}" font-size="15.5" fill="#FFFFFF">{esc(name)} '
            f'<tspan fill="{MUTED}">{pct:.1f}%</tspan></text>'
        )
        lx += (len(name) + 6) * 9 + 34
    H = int(legy + 44)
    body.append(
        f'<text x="{W-pad}" y="{H-18}" text-anchor="end" font-family="{MONO}" font-size="12" letter-spacing="1" fill="{MUTED}">'
        f'telemetry updated {st["updated"]} · refreshed daily by GitHub Actions</text>'
    )
    css = ".card { animation: fade 1s ease-out both; }"
    return Section(H, defs, css, panel(H) + "".join(body))


# --------------------------------------------------------------------------- #
# footer
# --------------------------------------------------------------------------- #
def footer():
    H = 300
    cy, rx, ry = 2000, 2000, 1800
    defs = f"""
    <radialGradient id="earth" cx=".5" cy="0" r=".6"><stop offset="0" stop-color="#3B4FD6"/><stop offset=".08" stop-color="#2A1670"/><stop offset=".6" stop-color="#0B0826"/><stop offset="1" stop-color="#03040D"/></radialGradient>
    <linearGradient id="atmo" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="{BLUE}" stop-opacity="0"/><stop offset=".3" stop-color="{BLUE}"/><stop offset=".5" stop-color="{MAGENTA}"/><stop offset=".7" stop-color="{PINK}"/><stop offset="1" stop-color="{PINK}" stop-opacity="0"/></linearGradient>
    <linearGradient id="fg" gradientUnits="userSpaceOnUse" x1="300" y1="0" x2="900" y2="0" spreadMethod="reflect">
      <stop offset="0" stop-color="{LIGHTBLUE}"/><stop offset=".5" stop-color="{MAGENTA}"/><stop offset="1" stop-color="{PINK}"/>
      <animateTransform attributeName="gradientTransform" type="translate" values="0 0;600 0" dur="6s" repeatCount="indefinite"/>
    </linearGradient>
    """
    css = """
  .breath { animation: breath 5s ease-in-out infinite; }
  @keyframes breath { 0%,100% { opacity: .55 } 50% { opacity: 1 } }
  .rise { animation: rise 9s ease-in-out infinite; }
  @keyframes rise { 0%,100% { transform: translate(0,0) } 50% { transform: translate(0,-10px) } }
"""
    lights = "".join(
        f'<circle class="tw" cx="{x}" cy="{cy - ry*math.sqrt(1-((x-600)/rx)**2) + 14:.0f}" r="1.2" fill="#FFD36B" style="animation-delay:-{(x % 7)*0.6:.1f}s"/>'
        for x in range(40, 1180, 29)
    )
    body = f"""
  <g class="breath" filter="url(#glow)"><ellipse cx="600" cy="{cy}" rx="{rx}" ry="{ry}" stroke="url(#atmo)" stroke-width="5"/></g>
  <ellipse cx="600" cy="{cy}" rx="{rx}" ry="{ry}" fill="url(#earth)"/>
  <ellipse cx="600" cy="{cy}" rx="{rx}" ry="{ry}" stroke="url(#atmo)" stroke-width="1.5"/>
  {lights}
  <g><animateMotion dur="20s" repeatCount="indefinite" path="M-60 170 Q 600 110 1260 170"/>
    <rect x="-4" y="-4" width="8" height="8" rx="1" fill="#FFFFFF"/>
    <rect x="-24" y="-3" width="16" height="6" fill="{BLUE}"/><rect x="8" y="-3" width="16" height="6" fill="{BLUE}"/>
    <line x1="-8" y1="0" x2="8" y2="0" stroke="#FFFFFF"/></g>
  <g text-anchor="middle" class="rise">
    <text x="600" y="88" font-family="{SANS}" font-size="38" font-weight="800" letter-spacing="2" fill="url(#fg)" filter="url(#glow)">Thanks for stopping by</text>
    <text x="600" y="126" font-family="{MONO}" font-size="16" letter-spacing="3" fill="{SOFT}">// automate the boring stuff · see you in orbit</text>
  </g>
"""
    return Section(H, defs, css, body)


# --------------------------------------------------------------------------- #
# compose: one canvas, continuous space background
# --------------------------------------------------------------------------- #
def scope(sec: Section, p: str):
    """Prefix ids, classes and keyframes so sections can share one document."""
    defs, css, body = common_defs() + sec.defs, BASE_CSS + sec.css, sec.body
    ids = sorted(set(re.findall(r'\bid="([^"]+)"', defs + body)), key=len, reverse=True)

    def fix_ids(s):
        for i in ids:
            s = s.replace(f'id="{i}"', f'id="{p}{i}"').replace(f"url(#{i})", f"url(#{p}{i})").replace(f'href="#{i}"', f'href="#{p}{i}"')
        return s

    classes = set()
    for attr in re.findall(r'class="([^"]+)"', body):
        classes.update(attr.split())
    body = re.sub(r'class="([^"]+)"', lambda m: 'class="' + " ".join(p + c for c in m.group(1).split()) + '"', body)
    css = re.sub(r"\.([A-Za-z][\w-]*)", lambda m: "." + p + m.group(1) if m.group(1) in classes else m.group(0), css)
    frames = set(re.findall(r"@keyframes\s+([\w-]+)", css))
    css = re.sub(r"(@keyframes\s+|animation:\s*)([\w-]+)", lambda m: m.group(1) + (p + m.group(2) if m.group(2) in frames else m.group(2)), css)
    return fix_ids(defs), css, fix_ids(body)


def compose(sections):
    gap = 12
    placed, y = [], 0
    for sec in sections:
        placed.append((y, sec))
        y += sec.h + gap
    H = y - gap

    # global background
    rnd = random.Random(42)
    nebulae = []
    for i, y0 in enumerate(range(0, H, 520)):
        col = ["nebB", "nebV", "nebP"][i % 3]
        x = rnd.choice([180, 420, 800, 1020])
        cls = "drift1" if i % 2 else "drift2"
        nebulae.append(f'<ellipse class="{cls}" cx="{x}" cy="{y0 + rnd.randint(80, 420)}" rx="{rnd.randint(320, 460)}" ry="{rnd.randint(160, 240)}" fill="url(#{col})"/>')
    ss_specs = [(rnd.randint(500, 1150), rnd.randint(40, H - 200), round(rnd.uniform(0, 12), 1), round(rnd.uniform(8, 14), 1), rnd.randint(200, 300)) for _ in range(6)]
    sdefs, scss, sels = shooting_stars(ss_specs)
    bg = Section(H, sdefs + f"""
    <linearGradient id="bg" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0" stop-color="#05061A"/><stop offset=".25" stop-color="{NAVY}"/><stop offset=".5" stop-color="#120A30"/>
      <stop offset=".75" stop-color="{NAVY}"/><stop offset="1" stop-color="#05061A"/>
    </linearGradient>
    <radialGradient id="nebB"><stop offset="0" stop-color="{BLUE}" stop-opacity=".45"/><stop offset="1" stop-color="{BLUE}" stop-opacity="0"/></radialGradient>
    <radialGradient id="nebV"><stop offset="0" stop-color="{VIOLET}" stop-opacity=".42"/><stop offset="1" stop-color="{VIOLET}" stop-opacity="0"/></radialGradient>
    <radialGradient id="nebP"><stop offset="0" stop-color="{PINK}" stop-opacity=".32"/><stop offset="1" stop-color="{PINK}" stop-opacity="0"/></radialGradient>
    """, scss + """
  .drift1 { animation: drift 18s ease-in-out infinite alternate; }
  .drift2 { animation: drift 24s ease-in-out -6s infinite alternate-reverse; }
  @keyframes drift { from { transform: translate(-20px, 8px) } to { transform: translate(25px,-10px) } }
""", f'<rect width="{W}" height="{H}" fill="url(#bg)"/>{"".join(nebulae)}{stars(int(H / 9), W, H, 1)}{sels}')

    all_defs, all_css, parts = [], [], []
    d, c, b = scope(bg, "g")
    all_defs.append(d)
    all_css.append(c)
    parts.append(b)
    for n, (y0, sec) in enumerate(placed):
        d, c, b = scope(sec, f"s{n}")
        all_defs.append(d)
        all_css.append(c)
        parts.append(f'<svg x="0" y="{y0}" width="{W}" height="{sec.h}" viewBox="0 0 {W} {sec.h}">{b}</svg>')
    title = "Augusto Viceli — Software Engineering student, automation enthusiast, Arch Linux user"
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" fill="none" role="img" aria-label="{esc(title)}">
<title>{esc(title)}</title>
<defs>{''.join(all_defs)}<clipPath id="canvas"><rect width="{W}" height="{H}" rx="24"/></clipPath>
<linearGradient id="edge" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="{BLUE}"/><stop offset=".5" stop-color="{MAGENTA}"/><stop offset="1" stop-color="{PINK}"/></linearGradient></defs>
<style>{''.join(all_css)}</style>
<g clip-path="url(#canvas)">
{''.join(parts)}
</g>
<rect x=".75" y=".75" width="{W-1.5}" height="{H-1.5}" rx="24" stroke="url(#edge)" stroke-opacity=".5" stroke-width="1.5"/>
</svg>
"""


def main():
    st = load_stats()
    sections = [
        header(),
        section_title("01", "About Me", "mission log"),
        terminal(),
        section_title("02", "What I Like Working With", "orbit of interests"),
        interests(),
        section_title("03", "Tech Stack", "tech galaxy"),
        tech_galaxy(),
        section_title("04", "Mission Manifest", "full stack payload"),
        manifest(),
        section_title("05", "GitHub Telemetry", "live data"),
        telemetry(st),
        footer(),
    ]
    (OUT / "profile.svg").write_text(compose(sections))
    print(f"profile.svg written ({(OUT / 'profile.svg').stat().st_size // 1024} KB)")


if __name__ == "__main__":
    main()
