#!/usr/bin/env python3
"""Generate the animated SVG cards shown on the GitHub profile page.

Reads the public contribution calendar from the GitHub GraphQL API and writes
self-contained SVGs to assets/. Standard library only.

    GITHUB_TOKEN=... python3 scripts/generate_cards.py
"""
import datetime as dt
import json
import os
import urllib.request
from html import escape
from pathlib import Path

LOGIN = "takeshi-io"
NAME = "Takeshi Dilshan"
CODE = [
    ("role", '"Full-Stack Developer"'),
    ("company", '"Chathra Innovations"'),
    ("base", '"Colombo, Sri Lanka"'),
    ("stack", '["TypeScript", "Python"]'),
    ("focus", '"reliable web apps"'),
]
OUT = Path(__file__).resolve().parent.parent / "assets"

W = 840
BG, PANEL, LINE = "#0b1020", "#121a30", "#25304d"
INK, INK2, MUTED = "#f1f5ff", "#b4c0dc", "#8391b3"
CYAN, VIOLET, PINK, AMBER = "#22d3ee", "#a78bfa", "#f472b6", "#fbbf24"
RAMP = ["#0e5c73", "#0f86a3", "#1fb4d1", "#7ce7f7"]  # low -> high, one hue
SANS = "'Segoe UI',-apple-system,BlinkMacSystemFont,Ubuntu,Helvetica,Arial,sans-serif"
MONO = "ui-monospace,SFMono-Regular,Menlo,Consolas,monospace"

QUERY = """query($login:String!){user(login:$login){contributionsCollection{
contributionCalendar{totalContributions weeks{contributionDays{date contributionCount}}}}}}"""


def fetch_days():
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": QUERY, "variables": {"login": LOGIN}}).encode(),
        headers={"Authorization": f"Bearer {os.environ['GITHUB_TOKEN']}",
                 "User-Agent": "profile-cards"},
    )
    with urllib.request.urlopen(req, timeout=30) as res:
        body = json.load(res)
    if body.get("errors"):
        raise SystemExit(f"GitHub API error: {body['errors']}")
    cal = body["data"]["user"]["contributionsCollection"]["contributionCalendar"]
    days = [(dt.date.fromisoformat(d["date"]), d["contributionCount"])
            for w in cal["weeks"] for d in w["contributionDays"]]
    return cal["totalContributions"], sorted(days)


def streaks(days):
    """Return (current, longest), each as (length, first day, last day)."""
    runs, start = [], None
    for i, (day, n) in enumerate(days):
        if n and start is None:
            start = day
        if start and (not n or i == len(days) - 1):
            end = day if n else days[i - 1][0]
            runs.append(((end - start).days + 1, start, end))
            start = None
    longest = max(runs, key=lambda r: r[0], default=(0, None, None))
    # A day with no contributions yet does not end the streak until it is over.
    alive = runs and (days[-1][0] - runs[-1][2]).days <= 1
    return (runs[-1] if alive else (0, None, None)), longest


def short(day):
    return f"{day:%b} {day.day}"


def span(run):
    if not run[0]:
        return "Starts with the next commit"
    return short(run[1]) if run[1] == run[2] else f"{short(run[1])} – {short(run[2])}"


def mix(color, k):
    return "#" + "".join(f"{int(int(color[i:i + 2], 16) * k):02x}" for i in (1, 3, 5))


def text(x, y, s, size=13, fill=INK2, weight=400, anchor="start", font=SANS, extra=""):
    return (f'<text x="{x:.1f}" y="{y:.1f}" font-family="{font}" font-size="{size}" '
            f'font-weight="{weight}" fill="{fill}" text-anchor="{anchor}" {extra}>{escape(s)}</text>')


def svg(height, title, body, css="", defs=""):
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{height}" viewBox="0 0 {W} {height}" role="img" aria-label="{escape(title)}">
<title>{escape(title)}</title>
<style>
@keyframes rise{{from{{opacity:0;transform:translateY(14px)}}to{{opacity:1;transform:none}}}}
@keyframes drop{{from{{opacity:0;transform:translateY(-46px)}}to{{opacity:1;transform:none}}}}
@keyframes draw{{from{{stroke-dashoffset:1}}to{{stroke-dashoffset:0}}}}
@keyframes fade{{from{{opacity:0}}to{{opacity:1}}}}
@keyframes grow{{from{{transform:scaleX(0)}}to{{transform:none}}}}
.rise{{animation:rise .7s cubic-bezier(.2,.8,.2,1) both}}
.drop{{animation:drop .6s cubic-bezier(.2,.9,.3,1) both}}
.fade{{animation:fade .8s ease-out both}}
{css}
@media(prefers-reduced-motion:reduce){{*{{animation:none!important}}}}
</style>
<defs><clipPath id="card"><rect width="{W}" height="{height}" rx="18"/></clipPath>{defs}</defs>
<g clip-path="url(#card)"><rect width="{W}" height="{height}" fill="{BG}"/>{body}</g>
</svg>
"""


def banner():
    h = 270
    defs = "".join(
        f'<radialGradient id="g{i}"><stop offset="0" stop-color="{c}" stop-opacity=".6"/>'
        f'<stop offset="1" stop-color="{c}" stop-opacity="0"/></radialGradient>'
        for i, c in enumerate([VIOLET, CYAN, PINK]))
    defs += (f'<linearGradient id="name" x1="0" x2="1"><stop offset="0" stop-color="{CYAN}"/>'
             f'<stop offset=".5" stop-color="{VIOLET}"/><stop offset="1" stop-color="{PINK}"/></linearGradient>'
             f'<pattern id="dots" width="24" height="24" patternUnits="userSpaceOnUse">'
             f'<circle cx="2" cy="2" r="1" fill="#fff" opacity=".13"/></pattern>')
    css = """
@keyframes a{to{transform:translate(90px,34px)}}
@keyframes b{to{transform:translate(-110px,-30px)}}
@keyframes c{to{transform:translate(70px,-44px)}}
@keyframes blink{50%{opacity:0}}
.a{animation:a 9s ease-in-out infinite alternate}
.b{animation:b 11s ease-in-out infinite alternate}
.c{animation:c 13s ease-in-out infinite alternate}
.blink{animation:blink 1.1s steps(1) infinite}"""
    p = [f'<ellipse class="a" cx="120" cy="30" rx="300" ry="190" fill="url(#g0)"/>',
         f'<ellipse class="b" cx="480" cy="270" rx="320" ry="180" fill="url(#g1)"/>',
         f'<ellipse class="c" cx="760" cy="40" rx="280" ry="190" fill="url(#g2)"/>',
         f'<rect width="{W}" height="{h}" fill="url(#dots)"/>']
    first, last = NAME.split(" ", 1)
    p += ['<g class="rise">', text(44, 86, "Hi, I’m", 20, INK, 500), "</g>",
          '<g class="rise" style="animation-delay:.12s">',
          text(41, 142, first, 56, "url(#name)", 800, extra='letter-spacing="-1.5"'),
          text(41, 198, last, 56, "url(#name)", 800, extra='letter-spacing="-1.5"'), "</g>"]
    x, y, w, bh = 424, 38, 376, 194
    p += ['<g class="rise" style="animation-delay:.25s">',
          f'<rect x="{x}" y="{y}" width="{w}" height="{bh}" rx="12" fill="{BG}" fill-opacity=".86" stroke="#fff" stroke-opacity=".16"/>']
    p += [f'<circle cx="{x + 20 + i * 17}" cy="{y + 19}" r="5" fill="{c}"/>'
          for i, c in enumerate(["#ff5f57", "#febc2e", "#28c840"])]
    p.append(text(x + w - 16, y + 23, "takeshi.ts", 12, MUTED, anchor="end", font=MONO))

    def code(row, spans, cursor=False):
        t = "".join(f'<tspan fill="{c}">{escape(s)}</tspan>' for s, c in spans)
        cur = f'<tspan class="blink" fill="{CYAN}">▌</tspan>' if cursor else ""
        return (f'<text class="fade" style="animation-delay:{.5 + row * .16:.2f}s" x="{x + 20}" y="{y + 54 + row * 21}" '
                f'font-family="{MONO}" font-size="13.5" xml:space="preserve">{t}{cur}</text>')

    p.append(code(0, [("const ", PINK), ("takeshi", CYAN), (" = {", INK2)]))
    for i, (k, v) in enumerate(CODE, 1):
        p.append(code(i, [(f"  {k}", VIOLET), (": ", INK2), (v, AMBER), (",", INK2)]))
    p.append(code(len(CODE) + 1, [("};", INK2)], True))
    p.append("</g>")
    return svg(h, f"{NAME}, Full-Stack Developer at Chathra Innovations", "".join(p), css, defs)


def stats(total, days):
    current, longest = streaks(days)
    best = max(days, key=lambda d: d[1])
    active = sum(1 for _, n in days if n)
    tiles = [
        (CYAN, "Contributions", f"{total:,}", f"across {active} active days"),
        (AMBER, "Current streak", f"{current[0]} day{'s' * (current[0] != 1)}", span(current)),
        (PINK, "Longest streak", f"{longest[0]} day{'s' * (longest[0] != 1)}", span(longest)),
        (VIOLET, "Best day", f"{best[1]:,}", f"contributions on {short(best[0])}" if best[1] else "Still to come"),
    ]
    p, gap, pad = [], 14, 20
    tw = (W - 2 * pad - 3 * gap) / 4
    for i, (c, label, value, note) in enumerate(tiles):
        x = pad + i * (tw + gap)
        p.append(f'<g class="rise" style="animation-delay:{i * .12:.2f}s">'
                 f'<rect x="{x:.1f}" y="20" width="{tw:.1f}" height="118" rx="12" fill="{PANEL}" stroke="{LINE}"/>'
                 f'<circle cx="{x + 21:.1f}" cy="45" r="5" fill="{c}"/>'
                 + text(x + 34, 49.5, label, 13, INK2, 600)
                 + text(x + 16, 96, value, 34, INK, 750, extra='letter-spacing="-.5"')
                 + text(x + 16, 121, note, 12, MUTED) + "</g>")
    return svg(158, f"{total} contributions, {current[0]}-day current streak, "
                    f"{longest[0]}-day longest streak", "".join(p))


def skyline(days):
    """Isometric contribution calendar. Bar height is linear in contributions."""
    last = days[-1][0]
    first_active = next((d for d, n in days if n), last)
    sunday = lambda d: d - dt.timedelta(days=(d.weekday() + 1) % 7)
    weeks = min(53, max(8, (sunday(last) - sunday(first_active)).days // 7 + 1))
    start = sunday(last) - dt.timedelta(weeks=weeks - 1)
    counts = dict(days)
    peak = max(max(counts.values()), 1)

    tw = min(64.0, 2 * (W - 80) / (weeks + 7))
    th, lift = tw * .5, 96
    ground = (weeks + 7) * th / 2
    height = round(max(ground + lift + 84, 340))
    ox = W / 2 - (weeks - 7) * tw / 4
    oy = height - ground - 40
    at = lambda w, d: (ox + (w - d) * tw / 2, oy + (w + d) * th / 2)
    poly = lambda pts, fill, extra="": (
        f'<polygon points="{" ".join(f"{a:.1f},{b:.1f}" for a, b in pts)}" fill="{fill}" {extra}/>')

    p, tag = [], ""
    for w, d in sorted(((w, d) for w in range(weeks) for d in range(7)), key=sum):
        day = start + dt.timedelta(weeks=w, days=d)
        if day > last:
            continue
        n = counts.get(day, 0)
        g = .06  # gap between tiles
        top, right, bottom, left = at(w + g, d + g), at(w + 1 - g, d + g), at(w + 1 - g, d + 1 - g), at(w + g, d + 1 - g)
        if not n:
            p.append(poly([top, right, bottom, left], PANEL, f'stroke="{LINE}" stroke-width=".8"'))
            continue
        z = 5 + (lift - 5) * n / peak
        color = RAMP[min(3, int(4 * n / (peak + 1)))]
        up = lambda q: (q[0], q[1] - z)
        p.append(f'<g class="drop" style="animation-delay:{(w * 7 + d) * 2.2 / (weeks * 7):.2f}s">'
                 + poly([up(left), up(bottom), bottom, left], mix(color, .72))
                 + poly([up(bottom), up(right), right, bottom], mix(color, .5))
                 + poly([up(top), up(right), up(bottom), up(left)], color) + "</g>")
        if n == peak:
            cx, cy = at(w + .5, d + .5)
            tag = (f'<g class="fade" style="animation-delay:2.4s">'
                   f'<line x1="{cx:.1f}" y1="{cy - z - 3:.1f}" x2="{cx:.1f}" y2="{cy - z - 24:.1f}" stroke="{INK2}"/>'
                   + text(cx, cy - z - 31, f"{n} on {short(day)}", 13, INK, 650, "middle",
                          extra=f'stroke="{BG}" stroke-width="4" paint-order="stroke"') + "</g>")
    p.append(tag)
    p += [text(28, 42, "Contribution skyline", 18, INK, 700),
          text(28, 63, f"Last {weeks} weeks. Taller means a busier day.", 13, MUTED)]
    lx, ly = 28, height - 32
    p.append(text(lx, ly + 10, "Less", 12, MUTED))
    p += [f'<rect x="{lx + 34 + i * 18}" y="{ly}" width="13" height="13" rx="3" fill="{c}"/>'
          for i, c in enumerate([LINE] + RAMP)]
    p.append(text(lx + 34 + 5 * 18 + 4, ly + 10, "More", 12, MUTED))
    return svg(height, f"3D contribution calendar for the last {weeks} weeks", "".join(p))


def nice_max(v):
    step = next(s for m in range(9) for s in (1 * 10**m, 2 * 10**m, 5 * 10**m) if s * 4 >= v)
    return step * 4, step


def rhythm(days):
    h, recent = 290, days[-31:]
    top, base, x0, x1 = 86, 240, 58, 510
    ymax, step = nice_max(max(n for _, n in recent))
    px = lambda i: x0 + i * (x1 - x0) / (len(recent) - 1)
    py = lambda n: base - n * (base - top) / ymax
    p = [f'<rect x="14" y="14" width="522" height="{h - 28}" rx="12" fill="{PANEL}" stroke="{LINE}"/>',
         f'<rect x="550" y="14" width="276" height="{h - 28}" rx="12" fill="{PANEL}" stroke="{LINE}"/>',
         text(32, 44, "Last 31 days", 16, INK, 700), text(32, 63, "Contributions per day", 12.5, MUTED)]
    for v in range(0, ymax + 1, step):
        p.append(f'<line x1="{x0}" x2="{x1}" y1="{py(v):.1f}" y2="{py(v):.1f}" stroke="{LINE}"/>')
        p.append(text(x0 - 9, py(v) + 4, str(v), 11.5, MUTED, anchor="end"))
    for i in range(0, 31, 6):
        p.append(text(px(i), base + 20, short(recent[i][0]), 11.5, MUTED, anchor="middle"))
    pts = [(px(i), py(n)) for i, (_, n) in enumerate(recent)]
    line = "M" + "L".join(f"{a:.1f},{b:.1f}" for a, b in pts)
    p.append(f'<path class="fade" style="animation-delay:1.1s" d="{line}L{x1},{base}L{x0},{base}Z" fill="url(#area)"/>'
             f'<path class="draw" pathLength="1" d="{line}" fill="none" stroke="{VIOLET}" stroke-width="2.5" '
             f'stroke-linejoin="round" stroke-linecap="round"/>')
    ex, ey = pts[-1]
    p.append(f'<circle class="fade" style="animation-delay:1.6s" cx="{ex:.1f}" cy="{ey:.1f}" r="5" '
             f'fill="{VIOLET}" stroke="{PANEL}" stroke-width="2"/>')

    names = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
    totals = [sum(n for d, n in days if d.weekday() == i) for i in range(7)]
    peak = max(max(totals), 1)
    p += [text(568, 44, "By weekday", 16, INK, 700), text(568, 63, "Contributions, past year", 12.5, MUTED)]
    for i, (name, n) in enumerate(zip(names, totals)):
        y = 82 + i * 26
        bw = 162 * n / peak
        p.append(text(568, y + 11.5, name, 12.5, INK2))
        if n:
            p.append(f'<path class="grow" style="transform-origin:606px 0;animation-delay:{.3 + i * .09:.2f}s" '
                     f'd="M606,{y}h{max(bw - 4, 0):.1f}q4,0 4,4v6q0,4 -4,4h-{max(bw - 4, 0):.1f}z" fill="{PINK}"/>')
        p.append(text(606 + bw + (8 if n else 0), y + 11.5, str(n), 12.5, INK, 600))
    css = ".draw{stroke-dasharray:1;animation:draw 1.8s ease-out both}\n.grow{animation:grow .8s cubic-bezier(.2,.8,.2,1) both}"
    defs = (f'<linearGradient id="area" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{VIOLET}" '
            f'stop-opacity=".42"/><stop offset="1" stop-color="{VIOLET}" stop-opacity=".02"/></linearGradient>')
    return svg(h, "Contributions per day for the last 31 days, and by weekday", "".join(p), css, defs)


def main():
    total, days = fetch_days()
    OUT.mkdir(exist_ok=True)
    for name, card in {"banner": banner(), "stats": stats(total, days),
                       "skyline": skyline(days), "rhythm": rhythm(days)}.items():
        (OUT / f"{name}.svg").write_text(card, encoding="utf-8")
        print(f"wrote assets/{name}.svg")


if __name__ == "__main__":
    main()
