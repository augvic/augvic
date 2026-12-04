"""Generates the animated, space-themed SVGs used by the profile README.

Run:  python3 assets/generate.py
Palette comes from the profile picture.
"""
import math
import random
from pathlib import Path

OUT = Path(__file__).parent

NAVY = "#0D1028"
DEEP = "#05061A"
BLUE = "#2E5BFF"
VIOLET = "#8A2BE2"
MAGENTA = "#D61FF0"
PINK = "#FF2D6F"
SOFT = "#C9CCFF"
MUTED = "#8B90C8"

SANS = "'Segoe UI', Ubuntu, 'Helvetica Neue', Arial, sans-serif"
MONO = "'JetBrains Mono', 'Fira Code', Consolas, 'DejaVu Sans Mono', monospace"


def esc(s: str) -> str:
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


# --------------------------------------------------------------------------- #
# shared pieces
# --------------------------------------------------------------------------- #
BASE_CSS = """
  .tw { animation: tw 3s ease-in-out infinite; }
  @keyframes tw { 0%,100% { opacity: .15 } 50% { opacity: 1 } }
  .fade { animation: fade 1.4s ease-out both; }
  @keyframes fade { from { opacity: 0; transform: translateY(12px) } to { opacity: 1; transform: none } }
"""


def stars(n, w, h, seed, colors=("#FFFFFF", "#FFFFFF", "#C9CCFF", "#9DB2FF", "#F3B6FF"), rmax=1.5, avoid=None):
    rnd = random.Random(seed)
    out = []
    for _ in range(n):
        x, y = rnd.uniform(0, w), rnd.uniform(0, h)
        if avoid and avoid(x, y):
            continue
        r = rnd.choice([0.5, 0.6, 0.8, 1.0, rmax])
        c = rnd.choice(colors)
        d = rnd.uniform(-6, 0)
        dur = rnd.uniform(2, 6)
        out.append(
            f'<circle class="tw" cx="{x:.1f}" cy="{y:.1f}" r="{r}" fill="{c}" '
            f'style="animation-delay:{d:.2f}s;animation-duration:{dur:.2f}s"/>'
        )
    # a few bright "cross" stars
    for _ in range(max(3, n // 40)):
        x, y = rnd.uniform(20, w - 20), rnd.uniform(20, h - 20)
        if avoid and avoid(x, y):
            continue
        d = rnd.uniform(-5, 0)
        out.append(
            f'<g class="tw" style="animation-delay:{d:.2f}s;animation-duration:4s" opacity=".9">'
            f'<path d="M{x:.1f} {y-7:.1f} L{x+1:.1f} {y-1:.1f} L{x+7:.1f} {y:.1f} L{x+1:.1f} {y+1:.1f} '
            f'L{x:.1f} {y+7:.1f} L{x-1:.1f} {y+1:.1f} L{x-7:.1f} {y:.1f} L{x-1:.1f} {y-1:.1f}Z" fill="#FFFFFF"/>'
            f'<circle cx="{x:.1f}" cy="{y:.1f}" r="2.5" fill="{MAGENTA}" opacity=".5"/></g>'
        )
    return "\n".join(out)


def space_defs(prefix="s"):
    return f"""
    <linearGradient id="{prefix}bg" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0" stop-color="#03040D"/>
      <stop offset=".55" stop-color="{NAVY}"/>
      <stop offset="1" stop-color="#170A33"/>
    </linearGradient>
    <radialGradient id="{prefix}nebB"><stop offset="0" stop-color="{BLUE}" stop-opacity=".55"/><stop offset="1" stop-color="{BLUE}" stop-opacity="0"/></radialGradient>
    <radialGradient id="{prefix}nebV"><stop offset="0" stop-color="{VIOLET}" stop-opacity=".5"/><stop offset="1" stop-color="{VIOLET}" stop-opacity="0"/></radialGradient>
    <radialGradient id="{prefix}nebP"><stop offset="0" stop-color="{PINK}" stop-opacity=".4"/><stop offset="1" stop-color="{PINK}" stop-opacity="0"/></radialGradient>
    <linearGradient id="{prefix}brand" x1="0" y1="0" x2="1" y2="0">
      <stop offset="0" stop-color="{BLUE}"/><stop offset=".5" stop-color="{MAGENTA}"/><stop offset="1" stop-color="{PINK}"/>
    </linearGradient>
    <filter id="{prefix}glow" x="-50%" y="-50%" width="200%" height="200%">
      <feGaussianBlur stdDeviation="6" result="b"/>
      <feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge>
    </filter>
    <filter id="{prefix}soft" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="2.2"/></filter>
    """


def frame(w, h, prefix="s"):
    """Rounded dark panel with gradient border."""
    return (
        f'<rect x="1" y="1" width="{w-2}" height="{h-2}" rx="22" fill="url(#{prefix}bg)"/>'
        f'<rect x="1" y="1" width="{w-2}" height="{h-2}" rx="22" fill="none" stroke="url(#{prefix}brand)" stroke-opacity=".55" stroke-width="1.5"/>'
    )


def shooting_stars(specs):
    """specs: list of (x, y, delay, dur, len)"""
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


def svg(w, h, defs, css, body, title):
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" fill="none" role="img" aria-label="{esc(title)}">
  <title>{esc(title)}</title>
  <defs>{defs}</defs>
  <style>{BASE_CSS}{css}</style>
{body}
</svg>
"""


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
            x, y = rr * math.cos(a), rr * math.sin(a)
            k = min(1, r / 130)
            col = [SOFT, "#9DB2FF", BLUE, VIOLET, MAGENTA, PINK][min(5, int(k * 6))]
            size = rnd.choice([0.8, 1.0, 1.3, 1.7]) * (1.8 - k * 0.6)
            op = 1 - k * 0.35
            pts.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{size:.2f}" fill="{col}" opacity="{op:.2f}"/>')
    # dust
    for _ in range(160):
        r = abs(rnd.gauss(0, 55))
        a = rnd.uniform(0, 2 * math.pi)
        pts.append(
            f'<circle cx="{r*math.cos(a):.1f}" cy="{r*math.sin(a):.1f}" r=".6" fill="#FFFFFF" opacity="{rnd.uniform(.2,.7):.2f}"/>'
        )
    return f"""
  <g transform="translate({cx} {cy}) rotate(-22) scale(1 .48)">
    <ellipse rx="180" ry="180" fill="url(#galHalo)"/>
    <g>
      <animateTransform attributeName="transform" type="rotate" from="0" to="-360" dur="90s" repeatCount="indefinite"/>
      {''.join(pts)}
    </g>
    <circle r="26" fill="url(#galCore)">
      <animate attributeName="r" values="24;30;24" dur="5s" repeatCount="indefinite"/>
    </circle>
  </g>"""


def ringed_planet(cx, cy, r, gid, ring_tilt=-18, bob=8, dur=7):
    rx, ry = r * 1.9, r * 0.42
    return f"""
  <g>
    <animateTransform attributeName="transform" type="translate" values="0 0;0 -{bob};0 0" dur="{dur}s" repeatCount="indefinite"/>
    <circle cx="{cx}" cy="{cy}" r="{r*1.7}" fill="url(#{gid}Halo)"/>
    <g transform="rotate({ring_tilt} {cx} {cy})">
      <path d="M{cx-rx} {cy} A{rx} {ry} 0 0 1 {cx+rx} {cy}" stroke="url(#{gid}Ring)" stroke-width="5" opacity=".55"/>
    </g>
    <circle cx="{cx}" cy="{cy}" r="{r}" fill="url(#{gid}Body)"/>
    <circle cx="{cx}" cy="{cy}" r="{r}" fill="url(#{gid}Shade)"/>
    <g opacity=".35" clip-path="url(#{gid}Clip)">
      <path d="M{cx-r} {cy-r*.35} Q{cx} {cy-r*.5} {cx+r} {cy-r*.3}" stroke="#FFFFFF" stroke-width="3" opacity=".35"/>
      <path d="M{cx-r} {cy+r*.15} Q{cx} {cy} {cx+r} {cy+r*.2}" stroke="{PINK}" stroke-width="5" opacity=".5"/>
      <path d="M{cx-r} {cy+r*.5} Q{cx} {cy+r*.4} {cx+r} {cy+r*.55}" stroke="#FFFFFF" stroke-width="2" opacity=".3"/>
    </g>
    <g transform="rotate({ring_tilt} {cx} {cy})">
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
    W, H = 1200, 440
    sdefs, scss, sels = shooting_stars([(900, 60, 1, 7, 260), (520, 40, 4, 9, 300), (1150, 150, 6.5, 11, 220)])
    defs = space_defs() + sdefs + ringed_planet_defs("pl", 150, 318, 54, "#6F8BFF", VIOLET) + f"""
    <radialGradient id="galCore"><stop offset="0" stop-color="#FFFFFF"/><stop offset=".3" stop-color="#F3B6FF"/><stop offset=".7" stop-color="{MAGENTA}" stop-opacity=".5"/><stop offset="1" stop-color="{MAGENTA}" stop-opacity="0"/></radialGradient>
    <radialGradient id="galHalo"><stop offset="0" stop-color="{VIOLET}" stop-opacity=".45"/><stop offset=".6" stop-color="{BLUE}" stop-opacity=".12"/><stop offset="1" stop-color="{BLUE}" stop-opacity="0"/></radialGradient>
    <linearGradient id="nameGrad" gradientUnits="userSpaceOnUse" x1="0" y1="0" x2="1200" y2="0" spreadMethod="reflect">
      <stop offset="0" stop-color="#7FA0FF"/><stop offset=".33" stop-color="{MAGENTA}"/><stop offset=".66" stop-color="{PINK}"/><stop offset="1" stop-color="#7FA0FF"/>
      <animateTransform attributeName="gradientTransform" type="translate" values="0 0;1200 0" dur="8s" repeatCount="indefinite"/>
    </linearGradient>
    <radialGradient id="moon" cx=".3" cy=".3"><stop offset="0" stop-color="#FFFFFF"/><stop offset="1" stop-color="#8B90C8"/></radialGradient>
    <radialGradient id="redPl" cx=".3" cy=".3"><stop offset="0" stop-color="#FF8FB1"/><stop offset=".7" stop-color="{PINK}"/><stop offset="1" stop-color="#5A0A2A"/></radialGradient>
    <clipPath id="panel"><rect x="1" y="1" width="{W-2}" height="{H-2}" rx="22"/></clipPath>
    """
    css = scss + """
  .drift1 { animation: drift 18s ease-in-out infinite alternate; }
  .drift2 { animation: drift 24s ease-in-out -6s infinite alternate-reverse; }
  @keyframes drift { from { transform: translate(-20px, 8px) scale(1) } to { transform: translate(25px,-10px) scale(1.12) } }
  .t1 { animation-delay: .1s } .t2 { animation-delay: .5s } .t3 { animation-delay: .9s } .t4 { animation-delay: 1.3s }
  .line { stroke-dasharray: 520; stroke-dashoffset: 520; animation: draw 2s ease-out 1.1s forwards; }
  @keyframes draw { to { stroke-dashoffset: 0 } }
  .blink { animation: blink 1.1s steps(1) infinite; }
  @keyframes blink { 50% { opacity: 0 } }
"""
    avoid = lambda x, y: False
    body = f"""
  {frame(W, H)}
  <g clip-path="url(#panel)">
    <ellipse class="drift1" cx="300" cy="120" rx="380" ry="200" fill="url(#snebB)"/>
    <ellipse class="drift2" cx="800" cy="330" rx="420" ry="190" fill="url(#snebV)"/>
    <ellipse class="drift1" cx="1080" cy="90" rx="260" ry="160" fill="url(#snebP)"/>
    {stars(170, W, H, 1, avoid=avoid)}
    {sels}
    {galaxy(1030, 200)}
    {ringed_planet(150, 318, 54, "pl")}
    <!-- moon orbiting the ringed planet -->
    <g>
      <animateTransform attributeName="transform" type="translate" values="0 0;0 -8;0 0" dur="7s" repeatCount="indefinite"/>
      <circle r="9" fill="url(#moon)">
        <animateMotion dur="12s" repeatCount="indefinite" path="M50 318 A100 30 0 1 0 250 318 A100 30 0 1 0 50 318"/>
      </circle>
    </g>
    <!-- small red planet -->
    <g filter="url(#sglow)">
      <circle cx="95" cy="80" r="15" fill="url(#redPl)">
        <animate attributeName="cy" values="80;72;80" dur="9s" repeatCount="indefinite"/>
      </circle>
    </g>
    <!-- satellite crossing -->
    <g opacity=".85">
      <animateMotion dur="26s" repeatCount="indefinite" path="M-40 410 C 300 330, 700 420, 1240 360"/>
      <rect x="-3" y="-3" width="6" height="6" fill="#FFFFFF"/>
      <rect x="-16" y="-2" width="10" height="4" fill="{BLUE}"/>
      <rect x="6" y="-2" width="10" height="4" fill="{BLUE}"/>
      <circle r="1.6" cx="0" cy="-6" fill="{PINK}" class="blink"/>
    </g>
  </g>

  <!-- text -->
  <g text-anchor="middle">
    <text class="fade t1" x="600" y="140" font-family="{MONO}" font-size="14" letter-spacing="5" fill="{MUTED}">◉  MISSION CONTROL  ·  PROFILE  ·  EARTH / BRAZIL</text>
    <g filter="url(#sglow)">
      <text class="fade t2" x="600" y="222" font-family="{SANS}" font-size="70" font-weight="800" letter-spacing="5" fill="url(#nameGrad)">AUGUSTO VICELI</text>
    </g>
    <path class="line" d="M340 252 H860" stroke="url(#sbrand)" stroke-width="2" stroke-linecap="round"/>
    <text class="fade t3" x="600" y="292" font-family="{SANS}" font-size="19" fill="{SOFT}" letter-spacing="1.2">Software Engineering Student  <tspan fill="{MAGENTA}">✦</tspan>  Automation Enthusiast  <tspan fill="{MAGENTA}">✦</tspan>  Arch Linux User</text>
    <text class="fade t4" x="600" y="330" font-family="{MONO}" font-size="15" fill="{MUTED}">&gt; building tools that turn manual work into automated orbit<tspan class="blink" fill="{PINK}">▌</tspan></text>
  </g>
"""
    return svg(W, H, defs, css, body, "Augusto Viceli — Software Engineering Student, Automation Enthusiast, Arch Linux User")


# --------------------------------------------------------------------------- #
# section titles (transparent background: works on light and dark themes)
# --------------------------------------------------------------------------- #
def section_title(num, title, subtitle, fname):
    W, H = 1200, 96
    defs = f"""
    <linearGradient id="tg" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="{BLUE}"/><stop offset=".55" stop-color="{MAGENTA}"/><stop offset="1" stop-color="{PINK}"/></linearGradient>
    <linearGradient id="tl" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="{MAGENTA}" stop-opacity=".9"/><stop offset="1" stop-color="{BLUE}" stop-opacity="0"/></linearGradient>
    <radialGradient id="tp" cx=".3" cy=".3"><stop offset="0" stop-color="#9DB2FF"/><stop offset=".7" stop-color="{VIOLET}"/><stop offset="1" stop-color="#2A0F5C"/></radialGradient>
    """
    tw = len(title) * 21 + 120
    css = """
  .line { stroke-dasharray: 1200; stroke-dashoffset: 1200; animation: draw 2.4s ease-out .3s forwards; }
  @keyframes draw { to { stroke-dashoffset: 0 } }
"""
    rnd = random.Random(sum(map(ord, fname)))
    sparkles = "".join(
        f'<circle class="tw" cx="{rnd.uniform(tw+40, 1180):.0f}" cy="{rnd.uniform(15, 80):.0f}" r="{rnd.choice([1,1.3,1.8])}" '
        f'fill="{rnd.choice([BLUE, VIOLET, MAGENTA, PINK])}" style="animation-delay:{rnd.uniform(-4,0):.2f}s"/>'
        for _ in range(26)
    )
    body = f"""
  <g transform="translate(34 48)">
    <ellipse rx="27" ry="8" stroke="{MAGENTA}" stroke-opacity=".35" transform="rotate(-20)"/>
    <circle r="14" fill="url(#tp)"/>
    <circle r="4" fill="{PINK}">
      <animateMotion dur="4s" repeatCount="indefinite" path="M-27 0 A27 8 0 1 0 27 0 A27 8 0 1 0 -27 0" rotate="0"/>
    </circle>
  </g>
  <text class="fade" x="78" y="41" font-family="{MONO}" font-size="13" letter-spacing="4" fill="{VIOLET}">{num}  ·  {esc(subtitle.upper())}</text>
  <text class="fade" x="76" y="74" font-family="{SANS}" font-size="32" font-weight="800" letter-spacing="1" fill="url(#tg)">{esc(title)}</text>
  <path class="line" d="M{tw} 62 H1190" stroke="url(#tl)" stroke-width="1.5"/>
  {sparkles}
"""
    (OUT / fname).write_text(svg(W, H, defs, css, body, title))


# --------------------------------------------------------------------------- #
# about: terminal with typing animation
# --------------------------------------------------------------------------- #
def terminal():
    W = 1200
    CH = 10.2  # monospace char width at 17px
    LH = 32
    top = 92
    lines = [
        ("cmd", "whoami"),
        ("out", [("Augusto Viceli", "#FFFFFF"), (" — Software Engineering student & automation enthusiast", SOFT)]),
        ("cmd", "cat ./mission.txt"),
        ("out", [("Build solutions that ", SOFT), ("automate processes", MAGENTA), (", ", SOFT), ("reduce manual work", PINK), (" and ", SOFT), ("improve efficiency", "#7FA0FF"), (".", SOFT)]),
        ("cmd", "cat ./interests.txt"),
        ("out", [("Linux", "#7FA0FF"), ("  ·  ", MUTED), ("CLI tools", MAGENTA), ("  ·  ", MUTED), ("clean, practical software design", PINK)]),
        ("cmd", "fastfetch --short"),
        ("out", [("OS ", MUTED), ("Arch Linux x86_64", "#FFFFFF"), ("    Shell ", MUTED), ("bash", "#FFFFFF"), ("    Editor ", MUTED), ("Neovim", "#FFFFFF"), ("    Lang ", MUTED), ("Python", "#FFFFFF")]),
        ("cursor", ""),
    ]
    H = top + LH * len(lines) + 30
    prompt = [("augusto", MAGENTA), ("@", MUTED), ("arch", "#7FA0FF"), (" ~ ", SOFT), ("❯ ", PINK)]
    plen = sum(len(t) for t, _ in prompt)

    t = 0.6
    clips, rows = [], []
    for i, (kind, content) in enumerate(lines):
        y = top + i * LH
        x0 = 44
        if kind in ("cmd", "cursor"):
            p = "".join(f'<tspan fill="{c}">{esc(s)}</tspan>' for s, c in prompt)
            if kind == "cmd":
                n = len(content)
                cx = x0 + plen * CH
                step = 0.07
                vals = ";".join(f"{k*CH:.1f}" for k in range(n + 1))
                kt = ";".join(f"{k/(n):.4f}" for k in range(n + 1))
                clips.append(
                    f'<clipPath id="c{i}"><rect x="{cx-1}" y="{y-24}" height="34" width="0">'
                    f'<animate attributeName="width" begin="{t+0.35:.2f}s" dur="{n*step:.2f}s" values="{vals}" keyTimes="{kt}" calcMode="discrete" fill="freeze"/>'
                    f"</rect></clipPath>"
                )
                rows.append(
                    f'<g opacity="0"><set attributeName="opacity" to="1" begin="{t:.2f}s" fill="freeze"/>'
                    f'<text x="{x0}" y="{y}">{p}</text>'
                    f'<text x="{cx:.1f}" y="{y}" fill="#FFFFFF" clip-path="url(#c{i})">{esc(content)}</text></g>'
                )
                t += 0.35 + n * step + 0.35
            else:
                cx = x0 + plen * CH
                rows.append(
                    f'<g opacity="0"><set attributeName="opacity" to="1" begin="{t:.2f}s" fill="freeze"/>'
                    f'<text x="{x0}" y="{y}">{p}</text>'
                    f'<rect class="blink" x="{cx+2:.1f}" y="{y-17}" width="10" height="21" fill="{PINK}"/></g>'
                )
        else:
            spans = "".join(f'<tspan fill="{c}">{esc(s)}</tspan>' for s, c in content)
            rows.append(
                f'<g opacity="0"><set attributeName="opacity" to="1" begin="{t:.2f}s" fill="freeze"/>'
                f'<text x="{x0}" y="{y}">{spans}</text></g>'
            )
            t += 0.45

    defs = space_defs() + "".join(clips) + f'<clipPath id="panel"><rect x="1" y="1" width="{W-2}" height="{H-2}" rx="22"/></clipPath>'
    css = """
  .blink { animation: blink 1s steps(1) infinite; }
  @keyframes blink { 50% { opacity: 0 } }
  .scan { animation: scan 7s linear infinite; }
  @keyframes scan { from { transform: translateY(-120px) } to { transform: translateY(520px) } }
"""
    body = f"""
  {frame(W, H)}
  <g clip-path="url(#panel)">
    <ellipse cx="1050" cy="80" rx="300" ry="160" fill="url(#snebV)" opacity=".6"/>
    <ellipse cx="150" cy="{H}" rx="320" ry="140" fill="url(#snebB)" opacity=".5"/>
    {stars(70, W, H, 3)}
    <rect class="scan" x="0" y="0" width="{W}" height="90" fill="url(#scanG)" opacity=".06"/>
    <!-- window chrome -->
    <rect x="1" y="1" width="{W-2}" height="46" fill="#FFFFFF" fill-opacity=".03"/>
    <line x1="1" y1="47" x2="{W-1}" y2="47" stroke="#FFFFFF" stroke-opacity=".08"/>
    <circle cx="30" cy="24" r="6.5" fill="{PINK}"/>
    <circle cx="52" cy="24" r="6.5" fill="{MAGENTA}"/>
    <circle cx="74" cy="24" r="6.5" fill="{BLUE}"/>
    <text x="600" y="29" text-anchor="middle" font-family="{MONO}" font-size="13" fill="{MUTED}" letter-spacing="2">augusto@arch — ~/about — bash — 120×{len(lines)}</text>
  </g>
  <g font-family="{MONO}" font-size="17">
    {''.join(rows)}
  </g>
"""
    defs += f'<linearGradient id="scanG" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#FFFFFF" stop-opacity="0"/><stop offset=".5" stop-color="#FFFFFF"/><stop offset="1" stop-color="#FFFFFF" stop-opacity="0"/></linearGradient>'
    return svg(W, H, defs, css, body, "About Augusto: Software Engineering student, automation enthusiast, Arch Linux user")


# --------------------------------------------------------------------------- #
# interests: four animated cards
# --------------------------------------------------------------------------- #
def interests():
    W, H = 1200, 270
    cards = [
        ("Process Automation", ["RPA, internal tools", "and workflows"], "gear", BLUE),
        ("Python", ["Scripting, data handling", "and backend logic"], "code", VIOLET),
        ("Linux & Terminal", ["CLI workflows and", "productivity tools"], "term", MAGENTA),
        ("Problem Solving", ["Real-world problems,", "solved with software"], "orbit", PINK),
    ]
    cw, gap, x0, y0, ch = 270, 20, 30, 30, 210

    def icon(kind, cx, cy, col):
        if kind == "gear":
            return f"""
      <g transform="translate({cx} {cy})">
        <circle r="22" stroke="{col}" stroke-width="9" stroke-dasharray="7 6.8">
          <animateTransform attributeName="transform" type="rotate" from="0" to="360" dur="8s" repeatCount="indefinite"/>
        </circle>
        <circle r="12" fill="{NAVY}" stroke="{col}" stroke-width="3"/>
        <circle r="4" fill="#FFFFFF"/>
        <g transform="translate(30 -20)">
          <circle r="11" stroke="{MAGENTA}" stroke-width="5" stroke-dasharray="4.3 4.3">
            <animateTransform attributeName="transform" type="rotate" from="360" to="0" dur="5s" repeatCount="indefinite"/>
          </circle>
          <circle r="4" fill="{NAVY}" stroke="{MAGENTA}" stroke-width="2"/>
        </g>
      </g>"""
        if kind == "code":
            return f"""
      <g transform="translate({cx} {cy})" font-family="{MONO}" font-weight="700" text-anchor="middle">
        <text x="-20" y="10" font-size="34" fill="{col}">{{<animate attributeName="x" values="-20;-26;-20" dur="2.4s" repeatCount="indefinite"/></text>
        <text x="20" y="10" font-size="34" fill="{MAGENTA}">}}<animate attributeName="x" values="20;26;20" dur="2.4s" repeatCount="indefinite"/></text>
        <circle r="5" fill="#FFFFFF"><animate attributeName="r" values="3;6;3" dur="2.4s" repeatCount="indefinite"/></circle>
      </g>"""
        if kind == "term":
            return f"""
      <g transform="translate({cx-30} {cy-22})">
        <rect width="60" height="44" rx="7" fill="{NAVY}" stroke="{col}" stroke-width="2.5"/>
        <path d="M11 15 L19 22 L11 29" stroke="#FFFFFF" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"/>
        <rect class="blink" x="24" y="27" width="16" height="4" fill="{PINK}"/>
      </g>"""
        return f"""
      <g transform="translate({cx} {cy})">
        <ellipse rx="34" ry="12" stroke="{col}" stroke-opacity=".6" stroke-width="1.5" transform="rotate(-20)"/>
        <circle r="15" fill="url(#ip)"/>
        <circle r="5" fill="#FFFFFF">
          <animateMotion dur="3.5s" repeatCount="indefinite" path="M-32 11.6 A34 12 -20 1 0 32 -11.6 A34 12 -20 1 0 -32 11.6"/>
        </circle>
      </g>"""

    parts = []
    for i, (title, sub, kind, col) in enumerate(cards):
        x = x0 + i * (cw + gap)
        parts.append(f"""
    <g class="card" style="animation-delay:{i*0.18:.2f}s">
      <rect x="{x}" y="{y0}" width="{cw}" height="{ch}" rx="16" fill="#FFFFFF" fill-opacity=".035" stroke="{col}" stroke-opacity=".55"/>
      <rect x="{x}" y="{y0}" width="{cw}" height="4" rx="2" fill="{col}"/>
      <g clip-path="url(#cc{i})"><rect class="shine" x="{x-200}" y="{y0}" width="120" height="{ch}" fill="url(#shine)" style="animation-delay:{i*1.2:.1f}s"/></g>
      <circle cx="{x+cw/2}" cy="{y0+68}" r="40" fill="{col}" fill-opacity=".10"/>
      {icon(kind, x+cw/2, y0+68, col)}
      <text x="{x+cw/2}" y="{y0+140}" text-anchor="middle" font-family="{SANS}" font-size="20" font-weight="700" fill="#FFFFFF">{esc(title)}</text>
      <text x="{x+cw/2}" y="{y0+166}" text-anchor="middle" font-family="{SANS}" font-size="14.5" fill="{SOFT}">{esc(sub[0])}</text>
      <text x="{x+cw/2}" y="{y0+186}" text-anchor="middle" font-family="{SANS}" font-size="14.5" fill="{SOFT}">{esc(sub[1])}</text>
    </g>""")
    cclips = "".join(
        f'<clipPath id="cc{i}"><rect x="{x0+i*(cw+gap)}" y="{y0}" width="{cw}" height="{ch}" rx="16"/></clipPath>' for i in range(4)
    )
    defs = space_defs() + cclips + f"""
    <linearGradient id="shine" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#FFFFFF" stop-opacity="0"/><stop offset=".5" stop-color="#FFFFFF" stop-opacity=".09"/><stop offset="1" stop-color="#FFFFFF" stop-opacity="0"/></linearGradient>
    <radialGradient id="ip" cx=".3" cy=".3"><stop offset="0" stop-color="#FF8FB1"/><stop offset=".7" stop-color="{PINK}"/><stop offset="1" stop-color="#5A0A2A"/></radialGradient>
    <clipPath id="panel"><rect x="1" y="1" width="{W-2}" height="{H-2}" rx="22"/></clipPath>
    """
    css = """
  .card { animation: fade 1s ease-out both; }
  .shine { animation: shine 6s ease-in-out infinite; }
  @keyframes shine { 0% { transform: translateX(0) } 40%,100% { transform: translateX(560px) } }
  .blink { animation: blink 1s steps(1) infinite; }
  @keyframes blink { 50% { opacity: 0 } }
"""
    body = f"""
  {frame(W, H)}
  <g clip-path="url(#panel)">
    <ellipse cx="200" cy="40" rx="340" ry="140" fill="url(#snebB)" opacity=".6"/>
    <ellipse cx="1000" cy="250" rx="360" ry="150" fill="url(#snebP)" opacity=".6"/>
    {stars(60, W, H, 5)}
  </g>
  {''.join(parts)}
"""
    return svg(W, H, defs, css, body, "What I like working with: process automation, Python, Linux & terminal, problem solving")


# --------------------------------------------------------------------------- #
# tech galaxy: orbiting tech stack
# --------------------------------------------------------------------------- #
def tech_galaxy():
    W, H = 1200, 500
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
        orbit_paths.append(
            f'<ellipse cx="{cx}" cy="{cy}" rx="{rx}" ry="{ry}" stroke="{col}" stroke-opacity=".6" stroke-width="1.5" stroke-dasharray="3 6"/>'
        )
        for k, name in enumerate(names):
            w = len(name) * 9.6 + 46
            begin = -dur * k / len(names)
            planets.append(f"""
    <g>
      <animateMotion dur="{dur}s" begin="{begin:.2f}s" repeatCount="indefinite" path="{ell(rx, ry)}"/>
      <g>
        <animateTransform attributeName="transform" type="scale" dur="{dur}s" begin="{begin:.2f}s" repeatCount="indefinite"
          values=".95;1.1;.95;.8;.95" keyTimes="0;.25;.5;.75;1" calcMode="spline" keySplines=".4 0 .6 1;.4 0 .6 1;.4 0 .6 1;.4 0 .6 1"/>
        <animate attributeName="opacity" dur="{dur}s" begin="{begin:.2f}s" repeatCount="indefinite" values=".9;1;.9;.55;.9" keyTimes="0;.25;.5;.75;1"/>
        <rect x="{-w/2:.1f}" y="-18" width="{w:.1f}" height="36" rx="18" fill="#0B0E26" fill-opacity=".92" stroke="{col}" stroke-width="1.4"/>
        <circle cx="{-w/2+17:.1f}" cy="0" r="5.5" fill="{col}"/>
        <circle cx="{-w/2+17:.1f}" cy="0" r="9" fill="{col}" fill-opacity=".25"/>
        <text x="{-w/2+30:.1f}" y="6" font-family="{SANS}" font-size="17" font-weight="600" fill="#FFFFFF">{esc(name)}</text>
      </g>
    </g>""")

    defs = space_defs() + f"""
    <radialGradient id="sun" cx=".4" cy=".35"><stop offset="0" stop-color="#FFFFFF"/><stop offset=".35" stop-color="#FFD36B"/><stop offset=".75" stop-color="#3776AB"/><stop offset="1" stop-color="#1B2E6B"/></radialGradient>
    <radialGradient id="sunHalo"><stop offset=".3" stop-color="{MAGENTA}" stop-opacity=".55"/><stop offset=".6" stop-color="{BLUE}" stop-opacity=".18"/><stop offset="1" stop-color="{BLUE}" stop-opacity="0"/></radialGradient>
    <clipPath id="panel"><rect x="1" y="1" width="{W-2}" height="{H-2}" rx="22"/></clipPath>
    """
    css = """
  .pulse { animation: pulse 4s ease-in-out infinite; transform-origin: 600px 235px; }
  @keyframes pulse { 0%,100% { transform: scale(1); opacity: .85 } 50% { transform: scale(1.15); opacity: 1 } }
"""
    legend_items = [("Languages", BLUE), ("Frameworks & Libraries", MAGENTA), ("Data · Automation · Environment", PINK)]
    lx = 40
    legend = []
    for name, col in legend_items:
        legend.append(
            f'<circle cx="{lx+6}" cy="{H-28}" r="5" fill="{col}"/>'
            f'<text x="{lx+18}" y="{H-23}" font-family="{MONO}" font-size="13" fill="{SOFT}">{esc(name)}</text>'
        )
        lx += len(name) * 8 + 50
    body = f"""
  {frame(W, H)}
  <g clip-path="url(#panel)">
    <ellipse cx="600" cy="235" rx="560" ry="230" fill="url(#snebV)" opacity=".55"/>
    <ellipse cx="180" cy="80" rx="260" ry="140" fill="url(#snebB)" opacity=".6"/>
    <ellipse cx="1040" cy="420" rx="260" ry="140" fill="url(#snebP)" opacity=".6"/>
    {stars(150, W, H, 9)}
  </g>
  {''.join(orbit_paths)}
  <circle class="pulse" cx="{cx}" cy="{cy}" r="90" fill="url(#sunHalo)"/>
  <circle cx="{cx}" cy="{cy}" r="42" fill="url(#sun)" filter="url(#sglow)"/>
  <circle cx="{cx}" cy="{cy}" r="54" stroke="#FFD36B" stroke-opacity=".5" stroke-dasharray="3 7">
    <animateTransform attributeName="transform" type="rotate" from="0 {cx} {cy}" to="360 {cx} {cy}" dur="20s" repeatCount="indefinite"/>
  </circle>
  <text x="{cx}" y="{cy+6}" text-anchor="middle" font-family="{SANS}" font-size="17" font-weight="800" fill="#0B0E26">Python</text>
  <text x="{cx}" y="{cy+82}" text-anchor="middle" font-family="{MONO}" font-size="11" letter-spacing="3" fill="{SOFT}" opacity=".8">CORE</text>
  {''.join(planets)}
  <text x="{W-40}" y="{H-23}" text-anchor="end" font-family="{MONO}" font-size="12" letter-spacing="2" fill="{MUTED}">ORBITAL VIEW · LIVE</text>
  {''.join(legend)}
"""
    return svg(W, H, defs, css, body, "Tech galaxy: Python at the core; JavaScript, TypeScript, HTML, CSS, Electron, Tailwind CSS, Django, Flask, SQLAlchemy, Pandas, xlwings, Selenium, Arch Linux, Neovim, Git")


# --------------------------------------------------------------------------- #
# footer: planet horizon
# --------------------------------------------------------------------------- #
def footer():
    W, H = 1200, 280
    sdefs, scss, sels = shooting_stars([(1000, 40, 2, 8, 240), (400, 30, 5.5, 10, 260)])
    defs = space_defs() + sdefs + f"""
    <radialGradient id="earth" cx=".5" cy="0" r=".6"><stop offset="0" stop-color="#3B4FD6"/><stop offset=".08" stop-color="#2A1670"/><stop offset=".6" stop-color="#0B0826"/><stop offset="1" stop-color="#03040D"/></radialGradient>
    <linearGradient id="atmo" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="{BLUE}" stop-opacity="0"/><stop offset=".3" stop-color="{BLUE}"/><stop offset=".5" stop-color="{MAGENTA}"/><stop offset=".7" stop-color="{PINK}"/><stop offset="1" stop-color="{PINK}" stop-opacity="0"/></linearGradient>
    <linearGradient id="fg" gradientUnits="userSpaceOnUse" x1="300" y1="0" x2="900" y2="0" spreadMethod="reflect">
      <stop offset="0" stop-color="#7FA0FF"/><stop offset=".5" stop-color="{MAGENTA}"/><stop offset="1" stop-color="{PINK}"/>
      <animateTransform attributeName="gradientTransform" type="translate" values="0 0;600 0" dur="6s" repeatCount="indefinite"/>
    </linearGradient>
    <clipPath id="panel"><rect x="1" y="1" width="{W-2}" height="{H-2}" rx="22"/></clipPath>
    """
    css = scss + """
  .breath { animation: breath 5s ease-in-out infinite; }
  @keyframes breath { 0%,100% { opacity: .55 } 50% { opacity: 1 } }
  .rise { animation: rise 9s ease-in-out infinite; }
  @keyframes rise { 0% { transform: translate(0,0) } 50% { transform: translate(0,-10px) } 100% { transform: translate(0,0) } }
"""
    body = f"""
  {frame(W, H)}
  <g clip-path="url(#panel)">
    <ellipse cx="600" cy="120" rx="520" ry="140" fill="url(#snebV)" opacity=".5"/>
    {stars(120, W, 200, 11)}
    {sels}
    <!-- planet horizon -->
    <g class="breath" filter="url(#sglow)"><ellipse cx="600" cy="1980" rx="2000" ry="1800" stroke="url(#atmo)" stroke-width="5"/></g>
    <ellipse cx="600" cy="1980" rx="2000" ry="1800" fill="url(#earth)"/>
    <ellipse cx="600" cy="1980" rx="2000" ry="1800" stroke="url(#atmo)" stroke-width="1.5"/>
    <!-- city lights -->
    {''.join(f'<circle class="tw" cx="{x}" cy="{1980 - 1800*math.sqrt(1-((x-600)/2000)**2) + 14:.0f}" r="1.2" fill="#FFD36B" style="animation-delay:-{(x%7)*0.6:.1f}s"/>' for x in range(40, 1180, 29))}
    <!-- orbiting station -->
    <g>
      <animateMotion dur="20s" repeatCount="indefinite" path="M-60 200 Q 600 120 1260 200"/>
      <rect x="-4" y="-4" width="8" height="8" rx="1" fill="#FFFFFF"/>
      <rect x="-24" y="-3" width="16" height="6" fill="{BLUE}"/><rect x="8" y="-3" width="16" height="6" fill="{BLUE}"/>
      <line x1="-8" y1="0" x2="8" y2="0" stroke="#FFFFFF"/>
    </g>
  </g>
  <g text-anchor="middle" class="rise">
    <text x="600" y="98" font-family="{SANS}" font-size="38" font-weight="800" letter-spacing="2" fill="url(#fg)" filter="url(#sglow)">Thanks for stopping by</text>
    <text x="600" y="136" font-family="{MONO}" font-size="15" letter-spacing="3" fill="{SOFT}">// automate the boring stuff · see you in orbit</text>
  </g>
"""
    return svg(W, H, defs, css, body, "Thanks for stopping by — automate the boring stuff")


if __name__ == "__main__":
    (OUT / "header.svg").write_text(header())
    (OUT / "about.svg").write_text(terminal())
    (OUT / "interests.svg").write_text(interests())
    (OUT / "tech-galaxy.svg").write_text(tech_galaxy())
    (OUT / "footer.svg").write_text(footer())
    section_title("01", "About Me", "mission log", "title-about.svg")
    section_title("02", "What I Like Working With", "orbit of interests", "title-interests.svg")
    section_title("03", "Tech Stack", "tech galaxy", "title-stack.svg")
    section_title("04", "GitHub Telemetry", "live data", "title-stats.svg")
    print("ok")
