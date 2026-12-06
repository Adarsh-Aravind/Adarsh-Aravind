#!/usr/bin/env python3
"""Build the animated SVGs used by README.md from live GitHub data.

Run it locally (`python scripts/generate.py`) or let the GitHub Action run it
every day. It needs no packages. Set GITHUB_TOKEN to avoid API rate limits.
Edit the PROFILE section below to change the words, stack or projects.
"""
import collections
import datetime as dt
import html
import json
import os
import re
import sys
import urllib.request

# ── PROFILE ────────────────────────────────────────────────────────────────
USER = os.environ.get("GH_USER", "Adarsh-Aravind")
NAME = "Adarsh Aravind"
FIRST_NAME = "Adarsh"
SUBTITLE = "AI & ML developer · Data science · Designer — Alappuzha, Kerala"
TAGLINE = "> trains the model. designs what you see."
SIGN_OFF = "thanks for stopping by — let's build something"

STACK = [  # (monogram, name, colour)
    ("Py", "Python", "#ffd43b"), ("PT", "PyTorch", "#f26b4f"),
    ("TF", "TensorFlow", "#ff9f1c"), ("HF", "Hugging Face", "#ffd21e"),
    ("TS", "TypeScript", "#58a6ff"), ("Re", "React Native", "#61dafb"),
    ("FA", "FastAPI", "#26c6a6"), ("Sb", "Supabase", "#3ecf8e"),
]

PROJECTS = [  # (repo, short description)
    ("NOVIA", "Private Android app for two: shared notes, todos, payments and milestones, synced in under two seconds with Supabase."),
    ("TARS", "Voice and text AI desktop assistant in a floating glass overlay (Alt+Space), running on local LLMs."),
    ("NUEROMESH", "Local AI 3D generation: turn a prompt, photo or video into a textured 3D mesh with Hunyuan3D."),
    ("Aviation-Intelligence-RAG", "Ask questions of aviation PDFs and get answers grounded in the text, with page and section citations."),
    ("BERT-Depression-Detection", "Fine-tuned bert-base-uncased that flags signs of depression in text, with a CLI for real-time inference."),
    ("apex-analog-triggers", "Turns the Hall-effect WASD keys of an APEX200 keyboard into analog Xbox triggers and steering."),
]

# ── LOOK ───────────────────────────────────────────────────────────────────
# Synced with adarsharavind.com (style.css :root): one accent on a near-black ground
ACCENT = "#ff4d1f"
BG, CARD, LINE, TEXT, MUTED, LINK = "#0c0c0e", "#141417", "#26262b", "#e6e8ec", "#9a9ea8", "#ff6a42"
DIM = "#c8cbd2"
SANS = "Geist,-apple-system,BlinkMacSystemFont,'Segoe UI','Noto Sans',Helvetica,Arial,sans-serif"
MONO = "'Geist Mono',ui-monospace,SFMono-Regular,'SF Mono',Menlo,Consolas,'Liberation Mono',monospace"
W = 916
LEVELS = ["#1c1c20", "#3d1a10", "#7a2810", "#c23a15", "#ff4d1f"]
LANG_COLORS = {
    "TypeScript": "#3178c6", "Python": "#3572a5", "JavaScript": "#f1e05a", "Rust": "#dea584",
    "Kotlin": "#a97bff", "Java": "#b07219", "C": "#555555", "C#": "#178600", "HTML": "#e34c26",
    "CSS": "#663399", "Go": "#00add8", "Shell": "#89e051", "PLpgSQL": "#336790",
}
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "assets")


# ── DATA ───────────────────────────────────────────────────────────────────
def get(url, raw=False):
    headers = {"User-Agent": "profile-readme-generator", "Accept": "application/vnd.github+json"}
    token = os.environ.get("GITHUB_TOKEN")
    if token and "api.github.com" in url:
        headers["Authorization"] = f"Bearer {token}"
    with urllib.request.urlopen(urllib.request.Request(url, headers=headers), timeout=30) as r:
        body = r.read().decode()
    return body if raw else json.loads(body)


def fetch():
    api = "https://api.github.com"
    user = get(f"{api}/users/{USER}")
    repos = get(f"{api}/users/{USER}/repos?per_page=100&type=owner")
    own = [r for r in repos if not r["fork"]]

    bytes_by_lang = collections.Counter()
    for r in own:
        bytes_by_lang.update(get(r["languages_url"]))

    year_ago = (dt.date.today() - dt.timedelta(days=365)).isoformat()
    prs = get(f"{api}/search/issues?q=author:{USER}+type:pr")["total_count"]
    issues = get(f"{api}/search/issues?q=author:{USER}+type:issue")["total_count"]
    commits = get(f"{api}/search/commits?q=author:{USER}+committer-date:%3E{year_ago}")["total_count"]

    page = get(f"https://github.com/users/{USER}/contributions", raw=True)
    total = re.search(r"([\d,]+)\s+contributions?\s+in the last year", page)
    days = re.findall(r'data-date="(\d{4}-\d\d-\d\d)"[^>]*?data-level="(\d)"', page)
    if not days:
        days = [(d, l) for l, d in re.findall(r'data-level="(\d)"[^>]*?data-date="(\d{4}-\d\d-\d\d)"', page)]
    if not total or not days:
        sys.exit("Could not read the contribution calendar; leaving the old SVGs in place.")
    days.sort()

    return {
        "followers": user["followers"],
        "public_repos": user["public_repos"],
        "prs": prs,
        "issues": issues,
        "commits": commits,
        "contributions": total.group(1),
        "days": days,
        "langs": bytes_by_lang,
        "repos": {r["name"]: r for r in repos},
    }


# ── SVG HELPERS ────────────────────────────────────────────────────────────
def esc(s):
    return html.escape(str(s), quote=True)


BASE_CSS = f"""
text{{font-family:{SANS}}} .mono{{font-family:{MONO}}}
@keyframes rise{{from{{opacity:0;transform:translateY(12px)}}to{{opacity:1;transform:none}}}}
.rise{{animation:rise .8s ease both}}
@media (prefers-reduced-motion:reduce){{*{{animation:none!important}}}}
"""


def svg(w, h, title, css, body):
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" '
        f'role="img" aria-labelledby="title">\n<title id="title">{esc(title)}</title>\n'
        f"<style>{BASE_CSS}{css}</style>\n{body}\n</svg>\n"
    )


def wave(amp, period, y, width, bottom):
    d = f"M0 {y}"
    x = 0
    while x < width:
        d += f" q{period / 4:g} {-amp} {period / 2:g} 0 t{period / 2:g} 0"
        x += period
    return d + f" V{bottom} H0 Z"


def typed(x, y, text, size, char_w, cover, duration, cursor_h):
    """A line that types itself out: a background-coloured cover slides right in steps."""
    n = len(text)
    width = round(n * char_w, 1)
    return (
        f'<text class="mono" x="{x}" y="{y}" font-size="{size}" fill="{DIM}" textLength="{width}" '
        f'lengthAdjust="spacingAndGlyphs">{esc(text)}</text>\n'
        f'<g style="animation:type{n} {duration}s infinite">'
        f'<rect x="{x}" y="{y - size}" width="{width + 24}" height="{size + 8}" fill="{cover}"/>'
        f'<rect x="{x + 1}" y="{y - size + 2}" width="9" height="{cursor_h}" fill="{ACCENT}" class="blink"/></g>\n'
    ), (
        f"@keyframes type{n}{{0%{{transform:translateX(0);animation-timing-function:steps({n},end)}}"
        f"45%,88%{{transform:translateX({width}px);animation-timing-function:steps({n},end)}}"
        f"100%{{transform:translateX(0)}}}}"
    )


# ── PIECES ─────────────────────────────────────────────────────────────────
def banner():
    h = 270
    line, kf = typed(40, 196, TAGLINE, 18, 10.8, BG, 7, 20)
    css = f"""
@keyframes drift{{to{{transform:translateX(-{W}px)}}}}
@keyframes blink{{50%{{opacity:0}}}} .blink{{animation:blink 1s steps(1) infinite}}
{kf}"""
    body = f"""<defs><clipPath id="c"><rect width="{W}" height="{h}" rx="14"/></clipPath></defs>
<g class="rise"><g clip-path="url(#c)">
<rect width="{W}" height="{h}" fill="{BG}"/>
<g style="animation:drift 14s linear infinite"><path d="{wave(14, 229, 222, W * 2, h)}" fill="{ACCENT}" fill-opacity=".08"/></g>
<g style="animation:drift 9s linear infinite"><path d="{wave(10, 152.67, 238, W * 2, h)}" fill="{ACCENT}" fill-opacity=".16"/></g>
<text class="mono" x="40" y="58" font-size="14" fill="{MUTED}">~/{esc(USER)} $ whoami</text>
<text x="40" y="118" font-size="50" font-weight="700" fill="{TEXT}" letter-spacing="-1">Hi, I'm <tspan fill="{ACCENT}">{esc(NAME)}</tspan></text>
<text x="40" y="154" font-size="16" fill="{DIM}">{esc(SUBTITLE)}</text>
{line}</g>
<rect x=".5" y=".5" width="{W - 1}" height="{h - 1}" rx="14" fill="none" stroke="{LINE}"/></g>"""
    return svg(W, h, f"Hi, I'm {NAME}. {SUBTITLE}. {TAGLINE[2:]}", css, body)


def stack():
    gap, n = 12, len(STACK)
    tw = (W - gap * (n - 1)) / n
    h = 100
    css = "@keyframes bob{0%,100%{transform:translateY(0)}50%{transform:translateY(-6px)}}"
    tiles = []
    for i, (mono, name, color) in enumerate(STACK):
        x = round(i * (tw + gap), 1)
        cx = round(x + tw / 2, 1)
        tiles.append(
            f'<g style="animation:bob 3.2s ease-in-out {i * 0.22:.2f}s infinite">'
            f'<rect x="{x + .5}" y="10.5" width="{tw - 1:.1f}" height="80" rx="10" fill="{CARD}" stroke="{LINE}"/>'
            f'<text class="mono" x="{cx}" y="50" font-size="20" font-weight="700" fill="{ACCENT}" text-anchor="middle">{esc(mono)}</text>'
            f'<text x="{cx}" y="74" font-size="12" fill="{MUTED}" text-anchor="middle">{esc(name)}</text></g>'
        )
    return svg(W, h, "Tech stack: " + ", ".join(s[1] for s in STACK), css, f'<g class="rise">{"".join(tiles)}</g>')


def languages(counter):
    total = sum(counter.values()) or 1
    top = counter.most_common(4)
    rows = [(k, round(100 * v / total)) for k, v in top]
    other = 100 - sum(p for _, p in rows)
    if other > 0:
        rows.append(("Other", other))
    return rows


def stats(d):
    cw, h = (W - 16) / 2, 216
    langs = languages(d["langs"])
    css = """
@keyframes ring{0%{stroke-dashoffset:251}40%,85%{stroke-dashoffset:40}100%{stroke-dashoffset:251}}
@keyframes grow{0%{transform:scaleX(0)}40%,88%{transform:scaleX(1)}100%{transform:scaleX(0)}}
.bar{transform-box:fill-box;transform-origin:left center;animation:grow 6s cubic-bezier(.6,0,.2,1) infinite}"""
    rows = [
        ("Commits, last 12 months", d["commits"]), ("Public repositories", d["public_repos"]),
        ("Pull requests", d["prs"]), ("Issues", d["issues"]), ("Followers", d["followers"]),
    ]
    left = [f'<rect x=".5" y=".5" width="{cw - 1}" height="{h - 1}" rx="12" fill="{CARD}" stroke="{LINE}"/>',
            f'<text x="24" y="40" font-size="16" font-weight="700" fill="{ACCENT}">{esc(FIRST_NAME)}\'s GitHub stats</text>']
    for i, (label, value) in enumerate(rows):
        y = 74 + i * 28
        left.append(f'<text x="24" y="{y}" font-size="14" fill="{MUTED}">{esc(label)}</text>'
                    f'<text class="mono" x="{cw - 152}" y="{y}" font-size="14" fill="{TEXT}" text-anchor="end">{value}</text>')
    rcx, rcy = cw - 76, h / 2
    left.append(
        f'<circle cx="{rcx}" cy="{rcy}" r="40" fill="none" stroke="{LINE}" stroke-width="8"/>'
        f'<circle cx="{rcx}" cy="{rcy}" r="40" fill="none" stroke="{ACCENT}" stroke-width="8" stroke-linecap="round" '
        f'stroke-dasharray="251" transform="rotate(-90 {rcx} {rcy})" style="animation:ring 6s ease-in-out infinite"/>'
        f'<text x="{rcx}" y="{rcy + 4}" font-size="22" font-weight="700" fill="{TEXT}" text-anchor="middle">{d["contributions"]}</text>'
        f'<text x="{rcx}" y="{rcy + 22}" font-size="11" fill="{MUTED}" text-anchor="middle">contributions</text>'
    )

    bw = cw - 48
    segs, x = [], 24.0
    for name, pct in langs:
        w = bw * pct / 100
        segs.append(f'<rect x="{x:.1f}" y="62" width="{w:.1f}" height="10" fill="{LANG_COLORS.get(name, MUTED)}"/>')
        x += w
    legend = []
    for i, (name, pct) in enumerate(langs):
        lx, ly = 24 + (i % 2) * (bw / 2), 108 + (i // 2) * 30
        legend.append(f'<circle cx="{lx + 5:.1f}" cy="{ly - 5}" r="5" fill="{LANG_COLORS.get(name, MUTED)}"/>'
                      f'<text x="{lx + 18:.1f}" y="{ly}" font-size="14" fill="{TEXT}">{esc(name)}'
                      f'<tspan class="mono" fill="{MUTED}" dx="8">{pct}%</tspan></text>')
    right = (f'<rect x=".5" y=".5" width="{cw - 1}" height="{h - 1}" rx="12" fill="{CARD}" stroke="{LINE}"/>'
             f'<text x="24" y="40" font-size="16" font-weight="700" fill="{ACCENT}">Most used languages</text>'
             f'<defs><clipPath id="bar"><rect x="24" y="62" width="{bw}" height="10" rx="5"/></clipPath></defs>'
             f'<rect x="24" y="62" width="{bw}" height="10" rx="5" fill="{LINE}"/>'
             f'<g clip-path="url(#bar)"><g class="bar">{"".join(segs)}</g></g>{"".join(legend)}')
    body = (f'<g class="rise">{"".join(left)}</g>'
            f'<g transform="translate({cw + 16} 0)"><g class="rise" style="animation-delay:.15s">{right}</g></g>')
    title = f"{d['commits']} commits in the last 12 months, {d['prs']} pull requests, {d['issues']} issues. Top languages: " + \
        ", ".join(f"{n} {p}%" for n, p in langs)
    return svg(W, h, title, css, body)


def contributions(d):
    first = dt.date.fromisoformat(d["days"][0][0])
    offset = (first.weekday() + 1) % 7  # GitHub weeks start on Sunday
    cols = (offset + len(d["days"]) + 6) // 7
    grid_w = cols * 16 - 3
    gx, gy, h = (W - grid_w) / 2, 58, 206
    css = """
@keyframes pop{0%,7%,100%{transform:scale(1);filter:brightness(1)}3%{transform:scale(1.45);filter:brightness(2.2)}}
.c{transform-box:fill-box;transform-origin:center;animation:pop 6s linear infinite}"""
    cells = []
    for i, (_, level) in enumerate(d["days"]):
        k = i + offset
        col, row = divmod(k, 7)
        cells.append(f'<rect class="c" x="{gx + col * 16:.0f}" y="{gy + row * 16}" width="13" height="13" rx="3" '
                     f'fill="{LEVELS[int(level)]}" style="animation-delay:{col * 0.09 + row * 0.012:.3f}s"/>')
    lx = W - 24 - 5 * 15 - 34
    legend = [f'<text x="{lx - 8}" y="{h - 20}" font-size="12" fill="{MUTED}" text-anchor="end">Less</text>']
    for i, c in enumerate(LEVELS):
        legend.append(f'<rect x="{lx + i * 15}" y="{h - 30}" width="11" height="11" rx="3" fill="{c}"/>')
    legend.append(f'<text x="{lx + 5 * 15 + 4}" y="{h - 20}" font-size="12" fill="{MUTED}">More</text>')
    body = (f'<g class="rise"><rect x=".5" y=".5" width="{W - 1}" height="{h - 1}" rx="12" fill="{BG}" stroke="{LINE}"/>'
            f'<text x="24" y="36" font-size="14" fill="{MUTED}">{d["contributions"]} contributions in the last year</text>'
            f'{"".join(cells)}{"".join(legend)}</g>')
    return svg(W, h, f"{d['contributions']} contributions in the last year", css, body)


def wrap(text, limit):
    lines, cur = [], ""
    for word in text.split():
        if cur and len(cur) + 1 + len(word) > limit:
            lines.append(cur)
            cur = word
        else:
            cur = f"{cur} {word}".strip()
    return lines + [cur]


BOOK = "M4 4.5A2.5 2.5 0 0 1 6.5 2H20v15H6.5A2.5 2.5 0 0 0 4 19.5z M4 19.5A2.5 2.5 0 0 0 6.5 22H20v-5"
STAR = "12 2 15.1 8.3 22 9.3 17 14.1 18.2 21 12 17.8 5.8 21 7 14.1 2 9.3 8.9 8.3"


def project(i, name, desc, repo):
    w, h = 450, 140
    lang = (repo or {}).get("language") or "—"
    stars = (repo or {}).get("stargazers_count", 0)
    lines = wrap(desc, 56)[:2]
    star_x = 40 + len(lang) * 7.6 + 18
    body = (
        f'<g class="rise" style="animation-delay:{i * 0.12:.2f}s">'
        f'<rect x=".5" y=".5" width="{w - 1}" height="{h - 1}" rx="12" fill="{CARD}" stroke="{LINE}"/>'
        f'<path d="{BOOK}" transform="translate(20 22) scale(.67)" fill="none" stroke="{MUTED}" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"/>'
        f'<text x="46" y="36" font-size="15" font-weight="700" fill="{LINK}">{esc(name)}</text>'
        f'<rect x="{w - 76}" y="22" width="56" height="20" rx="10" fill="none" stroke="{LINE}"/>'
        f'<text x="{w - 48}" y="36" font-size="12" fill="{MUTED}" text-anchor="middle">Public</text>'
        + "".join(f'<text x="20" y="{68 + k * 21}" font-size="14" fill="{MUTED}">{esc(t)}</text>' for k, t in enumerate(lines))
        + f'<circle cx="25" cy="{h - 25}" r="5" fill="{LANG_COLORS.get(lang, MUTED)}"/>'
        f'<text x="38" y="{h - 20}" font-size="13" fill="{MUTED}">{esc(lang)}</text>'
        f'<polygon points="{STAR}" transform="translate({star_x:.0f} {h - 32}) scale(.58)" fill="none" stroke="{MUTED}" stroke-width="2.4" stroke-linejoin="round"/>'
        f'<text x="{star_x + 18:.0f}" y="{h - 20}" font-size="13" fill="{MUTED}">{stars}</text></g>'
    )
    return svg(w, h, f"{name} ({lang}): {desc}", "", body)


def footer():
    h = 140
    n = len(SIGN_OFF)
    x = round((W - n * 9.6) / 2)
    line, kf = typed(x, 72, SIGN_OFF, 16, 9.6, BG, 6, 18)
    css = f"""
@keyframes drift{{to{{transform:translateX(-{W}px)}}}}
@keyframes blink{{50%{{opacity:0}}}} .blink{{animation:blink 1s steps(1) infinite}}
{kf}"""
    body = f"""<defs><clipPath id="c"><rect width="{W}" height="{h}" rx="14"/></clipPath></defs>
<g class="rise"><g clip-path="url(#c)">
<rect width="{W}" height="{h}" fill="{BG}"/>
<g style="animation:drift 11s linear infinite"><path d="{wave(12, 229, 104, W * 2, h)}" fill="{ACCENT}" fill-opacity=".14"/></g>
{line}</g>
<rect x=".5" y=".5" width="{W - 1}" height="{h - 1}" rx="14" fill="none" stroke="{LINE}"/></g>"""
    return svg(W, h, SIGN_OFF, css, body)


# ── MAIN ───────────────────────────────────────────────────────────────────
CACHE = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".last-data.json")


def main():
    if "--offline" in sys.argv:  # rebuild from the last fetch, e.g. after a design tweak
        with open(CACHE, encoding="utf-8") as f:
            data = json.load(f)
        data["langs"] = collections.Counter(data["langs"])
    else:
        data = fetch()
        with open(CACHE, "w", encoding="utf-8") as f:
            json.dump(data, f)
    os.makedirs(OUT, exist_ok=True)
    files = {
        "banner.svg": banner(),
        "stack.svg": stack(),
        "stats.svg": stats(data),
        "contributions.svg": contributions(data),
        "footer.svg": footer(),
    }
    for i, (name, desc) in enumerate(PROJECTS):
        files[f"project-{name.lower()}.svg"] = project(i % 2, name, desc, data["repos"].get(name))
    for name, content in files.items():
        with open(os.path.join(OUT, name), "w", encoding="utf-8", newline="\n") as f:
            f.write(content)
    print(f"Wrote {len(files)} SVGs to {os.path.normpath(OUT)}: {data['contributions']} contributions, "
          f"{data['commits']} commits, {data['followers']} followers")


if __name__ == "__main__":
    main()
