#!/usr/bin/env python3
"""Build the GitHub profile's images from the CSF site's own sources.

  python scripts/build.py --site ../Playbook/repo --fonts /path/to/fonts

Needs: fonttools. Fonts (OFL, from github.com/google/fonts):
  Cormorant.ttf  (CormorantGaramond[wght].ttf), Jost.ttf (Jost[wght].ttf)
Everything is drawn as vector paths (no web fonts), so it renders the same for every visitor.
GitHub shows README images without scripts or external files: each SVG is self-contained, and
its motion is plain CSS inside the SVG.
"""
import argparse, json, math, random, pathlib
from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen



ap = argparse.ArgumentParser()
ap.add_argument('--site', required=True)
ap.add_argument('--fonts', required=True)
args = ap.parse_args()
SITE = pathlib.Path(args.site)
FONTS = pathlib.Path(args.fonts)
OUT = pathlib.Path(__file__).resolve().parent.parent / 'assets'
OUT.mkdir(exist_ok=True)

CREAM, SAND, CORAL, INK = '#fffbd9', '#d4b077', '#f57e5c', '#0b0907'
URL = 'https://the-playbook-sigma-swart.vercel.app'

# ---------------------------------------------------------------- text as paths
_fonts = {}
def font(name, wght):
    key = (name, wght)
    if key not in _fonts:
        f = TTFont(FONTS / f'{name}.ttf')
        if 'fvar' in f:
            f = instantiateVariableFont(f, {'wght': wght}, inplace=False)
        _fonts[key] = f
    return _fonts[key]

def text_path(s, name, wght, size, x, y, tracking=0.0, anchor='start'):
    """SVG path data for `s` set at baseline (x, y); tracking in em. Returns (d, width)."""
    f = font(name, wght)
    gs = f.getGlyphSet()
    cmap = f.getBestCmap()
    upm = f['head'].unitsPerEm
    k = size / upm
    hmtx = f['hmtx']
    adv = []
    for ch in s:
        g = cmap.get(ord(ch), cmap.get(ord(' ')))
        adv.append((g, hmtx[g][0] * k + tracking * size))
    width = sum(a for _, a in adv) - tracking * size
    if anchor == 'middle':
        x -= width / 2
    elif anchor == 'end':
        x -= width
    pen = SVGPathPen(gs)
    cx = x
    for g, a in adv:
        gs[g].draw(TransformPen(pen, (k, 0, 0, -k, cx, y)))
        cx += a
    return pen.getCommands(), width

# ---------------------------------------------------------------- site sources
vec = json.loads((SITE / 'src/data/vectors.json').read_text())
logo_parts = vec['logo']['parts']
LB = (min(p['minX'] for p in logo_parts), min(p['minY'] for p in logo_parts),
      max(p['maxX'] for p in logo_parts), max(p['maxY'] for p in logo_parts))
logo_d = ''.join(p['d'] for p in logo_parts)
glyphs = vec['headline']['glyphs']
HB = (min(g['x0'] for g in glyphs), min(g['y0'] for g in glyphs), max(g['x1'] for g in glyphs), max(g['y1'] for g in glyphs))
head_d = ''.join(g['d'] for g in glyphs)

def placed(d, box, x, y, w):
    """transform attribute placing a path whose bounds are `box` at (x, y), `w` wide."""
    s = w / (box[2] - box[0])
    return f'transform="translate({x:.1f} {y:.1f}) scale({s:.4f}) translate({-box[0]:.1f} {-box[1]:.1f})"', s * (box[3] - box[1])

rnd = random.Random(7)

def starfield(W, H, n, clip_round=True):
    out = []
    for i in range(n):
        x, y = rnd.uniform(0, W), rnd.uniform(0, H)
        r = rnd.choice([0.5, 0.6, 0.7, 0.8, 1.0, 1.2, 1.5])
        op = rnd.uniform(0.25, 0.9)
        tw = rnd.random() < 0.35
        col = rnd.choice([CREAM, CREAM, CREAM, '#ffd9b0', '#bfe3ff'])
        cls = f' class="tw" style="animation-delay:{rnd.uniform(0, 6):.2f}s;animation-duration:{rnd.uniform(3, 7):.1f}s"' if tw else ''
        out.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r}" fill="{col}" opacity="{op:.2f}"{cls}/>')
    return '\n'.join(out)

# ---------------------------------------------------------------- 1. the banner
def banner():
    W, H = 1600, 560
    ribbon = 'M -40 470 C 220 520, 360 330, 610 380 S 980 520, 1180 360 S 1460 120, 1660 170'
    lx, ly = 0, 0
    lt, lh = placed(logo_d, LB, (W - 120) / 2, 70, 120)
    ht, hh = placed(head_d, HB, (W - 1040) / 2, 70 + lh + 34, 1040)
    tag_y = 70 + lh + 34 + hh + 70
    tag, _ = text_path('IDEAS  ·  SYSTEMS  ·  IMPACT', 'Jost', 400, 26, W / 2, tag_y, tracking=0.32, anchor='middle')
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" aria-label="Consistent Success Formula: Ideas, Systems, Impact">
<defs>
  <radialGradient id="bg" cx="70%" cy="20%" r="90%"><stop offset="0" stop-color="#1c120b"/><stop offset=".55" stop-color="#0d0a08"/><stop offset="1" stop-color="#070605"/></radialGradient>
  <radialGradient id="neb" cx="50%" cy="50%" r="50%"><stop offset="0" stop-color="{CORAL}" stop-opacity=".28"/><stop offset="1" stop-color="{CORAL}" stop-opacity="0"/></radialGradient>
  <linearGradient id="rib" x1="0" x2="1" y1="0" y2="0"><stop offset="0" stop-color="{CORAL}" stop-opacity="0"/><stop offset=".25" stop-color="{CORAL}"/><stop offset=".6" stop-color="#ffb46b"/><stop offset="1" stop-color="{CORAL}" stop-opacity="0"/></linearGradient>
  <filter id="glow" x="-10%" y="-50%" width="120%" height="200%"><feGaussianBlur stdDeviation="9"/></filter>
  <clipPath id="frame"><rect width="{W}" height="{H}" rx="28"/></clipPath>
</defs>
<style>
  .tw {{ animation: tw 5s ease-in-out infinite; }}
  @keyframes tw {{ 0%,100% {{ opacity: .15 }} 50% {{ opacity: 1 }} }}
  .flow {{ stroke-dasharray: 160 1400; animation: flow 7s linear infinite; }}
  @keyframes flow {{ from {{ stroke-dashoffset: 1560 }} to {{ stroke-dashoffset: 0 }} }}
  .drift {{ animation: drift 14s ease-in-out infinite alternate; }}
  @keyframes drift {{ from {{ transform: translate(0,0) }} to {{ transform: translate(-40px, 14px) }} }}
  .rise {{ animation: rise 1.6s cubic-bezier(.2,.7,.2,1) both; }}
  .rise2 {{ animation: rise 1.6s cubic-bezier(.2,.7,.2,1) .35s both; }}
  .rise3 {{ animation: rise 1.6s cubic-bezier(.2,.7,.2,1) .7s both; }}
  @keyframes rise {{ from {{ opacity: 0; transform: translateY(14px) }} to {{ opacity: 1; transform: none }} }}
  @media (prefers-reduced-motion: reduce) {{ .tw, .flow, .drift, .rise, .rise2, .rise3 {{ animation: none }} }}
</style>
<g clip-path="url(#frame)">
  <rect width="{W}" height="{H}" fill="url(#bg)"/>
  <ellipse class="drift" cx="1240" cy="150" rx="520" ry="260" fill="url(#neb)"/>
  <ellipse cx="260" cy="520" rx="420" ry="170" fill="url(#neb)" opacity=".55"/>
  {starfield(W, H, 170)}
  <path d="{ribbon}" fill="none" stroke="{CORAL}" stroke-width="16" opacity=".35" filter="url(#glow)"/>
  <path d="{ribbon}" fill="none" stroke="url(#rib)" stroke-width="3.2" stroke-linecap="round"/>
  <path class="flow" d="{ribbon}" fill="none" stroke="#fff2d6" stroke-width="3.4" stroke-linecap="round"/>
  <g class="rise"><path fill-rule="evenodd" fill="{CREAM}" {lt} d="{logo_d}"/></g>
  <g class="rise2"><path fill="{CREAM}" {ht} d="{head_d}"/></g>
  <g class="rise3"><path fill="{SAND}" d="{tag}"/></g>
  <rect width="{W}" height="{H}" rx="28" fill="none" stroke="#ffffff" stroke-opacity=".08"/>
</g>
</svg>'''

# ---------------------------------------------------------------- 2. buttons and labels
def button(label, primary, w=420, h=72):
    d, tw = text_path(label, 'Jost', 500, 22, w / 2 - 14 if primary else w / 2, h / 2 + 8, tracking=0.18, anchor='middle')
    arrow = ''
    if primary:
        ax = w / 2 + tw / 2 + 2
        arrow = f'<path d="M {ax:.1f} {h/2:.1f} h 22 m -8 -8 l 8 8 l -8 8" fill="none" stroke="#1a0d08" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"/>'
    fill, ink, stroke = (CORAL, '#1a0d08', CORAL) if primary else ('#120d09', CREAM, CORAL)
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img" aria-label="{label.title()}">
<rect x="1" y="1" width="{w-2}" height="{h-2}" rx="{(h-2)/2}" fill="{fill}" stroke="{stroke}" stroke-width="2"/>
<path fill="{ink}" d="{d}"/>{arrow}
</svg>'''

def label(text, w=1600, h=90, ink=SAND, line=SAND):
    d, tw = text_path(text, 'Jost', 500, 22, w / 2, 56, tracking=0.34, anchor='middle')
    x0, x1 = w / 2 - tw / 2 - 40, w / 2 + tw / 2 + 40
    star = lambda cx: f'<path d="M{cx} 40 l3 10 l10 3 l-10 3 l-3 10 l-3 -10 l-10 -3 l10 -3 z" fill="{CORAL}" transform="translate(0 -4)"/>'
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img" aria-label="{text.title()}">
<line x1="{x0-260}" y1="49" x2="{x0-14}" y2="49" stroke="{line}" stroke-opacity=".5"/><line x1="{x1+14}" y1="49" x2="{x1+260}" y2="49" stroke="{line}" stroke-opacity=".5"/>
{star(x0)}{star(x1)}
<path fill="{ink}" d="{d}"/>
</svg>'''

# ---------------------------------------------------------------- 4. the constellation
def constellation():
    W, H = 1600, 760
    topics = ['AI Systems', 'Computer Vision', 'Data Science', 'Cybersecurity', 'Quantum Computing', 'Astrophysics', 'Neurotechnology']
    pos = [(0.53, 0.46), (0.39, 0.3), (0.39, 0.62), (0.68, 0.3), (0.67, 0.62), (0.53, 0.78), (0.53, 0.16)]
    links = [(0, 1), (0, 2), (0, 3), (0, 4), (0, 6), (1, 2), (2, 5), (4, 5)]
    # spread the site's layout across the wide frame
    P = [((x - 0.53) * 1.9 * W * 0.55 + W / 2, (y - 0.47) * H * 1.08 + H / 2) for x, y in pos]
    lines = []
    for i, (a, b) in enumerate(links):
        (x1, y1), (x2, y2) = P[a], P[b]
        L = math.hypot(x2 - x1, y2 - y1)
        lines.append(f'<line x1="{x1:.0f}" y1="{y1:.0f}" x2="{x2:.0f}" y2="{y2:.0f}" stroke="{SAND}" stroke-opacity=".55" stroke-width="1.6" stroke-dasharray="{L:.0f}" style="--l:{L:.0f};animation-delay:{1.2 + i * 0.25:.2f}s" class="draw"/>')
    stars, labels = [], []
    for i, ((x, y), t) in enumerate(zip(P, topics)):
        stars.append(f'<g class="pop" style="animation-delay:{i * 0.18:.2f}s;transform-origin:{x:.0f}px {y:.0f}px"><circle cx="{x:.0f}" cy="{y:.0f}" r="14" fill="{CORAL}" opacity=".18"/><circle cx="{x:.0f}" cy="{y:.0f}" r="6" fill="{CREAM}"/></g>')
        left = x < W / 2 - 10
        d, _ = text_path(t.upper(), 'Jost', 450, 21, x + (-26 if left else 26), y + 7, tracking=0.14, anchor='end' if left else 'start')
        labels.append(f'<path class="fade" style="animation-delay:{0.3 + i * 0.18:.2f}s" fill="{CREAM}" d="{d}"/>')
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" aria-label="Knowledge constellation: {', '.join(topics)}">
<defs>
  <radialGradient id="kbg" cx="50%" cy="40%" r="75%"><stop offset="0" stop-color="#130e0a"/><stop offset="1" stop-color="#070605"/></radialGradient>
  <clipPath id="kf"><rect width="{W}" height="{H}" rx="28"/></clipPath>
</defs>
<style>
  .tw {{ animation: tw 5s ease-in-out infinite; }}
  @keyframes tw {{ 0%,100% {{ opacity: .15 }} 50% {{ opacity: 1 }} }}
  .draw {{ stroke-dashoffset: var(--l); animation: draw 1.6s ease forwards; }}
  @keyframes draw {{ to {{ stroke-dashoffset: 0 }} }}
  .pop {{ animation: pop .8s cubic-bezier(.2,.8,.2,1.4) both; }}
  @keyframes pop {{ from {{ opacity: 0; transform: scale(.2) }} to {{ opacity: 1; transform: none }} }}
  .fade {{ animation: fade 1s ease both; }}
  @keyframes fade {{ from {{ opacity: 0 }} to {{ opacity: 1 }} }}
  @media (prefers-reduced-motion: reduce) {{ .tw, .draw, .pop, .fade {{ animation: none; stroke-dashoffset: 0 }} }}
</style>
<g clip-path="url(#kf)">
  <rect width="{W}" height="{H}" fill="url(#kbg)"/>
  {starfield(W, H, 120)}
  {''.join(lines)}
  {''.join(stars)}
  {''.join(labels)}
  <rect width="{W}" height="{H}" rx="28" fill="none" stroke="#ffffff" stroke-opacity=".08"/>
</g>
</svg>'''

(OUT / 'banner.svg').write_text(banner())
(OUT / 'button-journey.svg').write_text(button('ENTER THE JOURNEY', True))
(OUT / 'button-stories.svg').write_text(button('READ THE STORIES', False))
(OUT / 'label-knowledge.svg').write_text(label('WHAT I KEEP LEARNING'))
# GitHub's light theme: darker ink so the titles stay readable on white
(OUT / 'label-knowledge-light.svg').write_text(label('WHAT I KEEP LEARNING', ink='#7a4a22', line='#a8784a'))
(OUT / 'constellation.svg').write_text(constellation())
# the project cards and the PROJECTS label are built by scripts/cards.py
for f in sorted(OUT.iterdir()):
    print(f'{f.name:28} {f.stat().st_size // 1024} KB')
