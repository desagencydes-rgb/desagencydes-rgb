#!/usr/bin/env python3
"""Build the profile's project cards and the PROJECTS label.

  python scripts/cards.py --playbook ../Playbook/repo --timelab ../TimeLAB-showcase \
      --koinesis ../KOINESIS-showcase --twinsite ../twinsite-platform --fonts /path/to/fonts

Each card has its own theme: a background drawn from the project's own images, the real
screen of the project in a window, and the project's colours and type.
Needs: Pillow, PyMuPDF (for the SVG sources), fonttools. Fonts (OFL): Inter.ttf, JetBrainsMono.ttf
in --fonts; Futura and Didot from macOS (--system-fonts).
The twinsite checkout must be on the platform-integration branch.
--extra holds what is not in those folders: noorixis/gen_*.png (images the NOORIXIS agents made,
from the NOORIXIS repository's data/exports) and accurency-s1.png (the second screen of accurency.vercel.app).
"""
import argparse, io, pathlib, random, re
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageOps
import fitz

ap = argparse.ArgumentParser()
for a in ('playbook', 'timelab', 'koinesis', 'twinsite', 'fonts'):
    ap.add_argument('--' + a, required=True)
ap.add_argument('--system-fonts', default='/System/Library/Fonts/Supplemental')
ap.add_argument('--extra', required=True, help='folder with noorixis/gen_*.png from the NOORIXIS repo and accurency-*.png screenshots of accurency.vercel.app')
ap.add_argument('--only', default='', help='comma-separated slugs')
args = ap.parse_args()
PB = pathlib.Path(args.playbook) / 'public/projects'
TL = pathlib.Path(args.timelab) / 'docs'
KO = pathlib.Path(args.koinesis) / 'assets/readme'
TW = pathlib.Path(args.twinsite) / 'docs/pitch/assets'
FONTS, SYS = pathlib.Path(args.fonts), pathlib.Path(args.system_fonts)
EX = pathlib.Path(args.extra)
OUT = pathlib.Path(__file__).resolve().parent.parent / 'assets'

R = 2.4  # every size below is in card units; the card is drawn R times larger, then saved at 1.2x

def u(v): return int(round(v * R))

# ---------------------------------------------------------------- type
def ttf(face, size):
    size = u(size)
    if face in ('inter', 'inter-bold', 'mono', 'mono-bold'):
        f = ImageFont.truetype(str(FONTS / ('Inter.ttf' if face.startswith('inter') else 'JetBrainsMono.ttf')), size)
        w = 700 if face.endswith('bold') else (500 if face == 'mono' else 400)
        f.set_variation_by_axes([w if a.get('name') in (b'Weight', 'Weight') else a['default'] for a in f.get_variation_axes()])
        return f
    file, idx = {'futura': ('Futura.ttc', 2), 'futura-medium': ('Futura.ttc', 0), 'didot': ('Didot.ttc', 0),
                 'didot-italic': ('Didot.ttc', 1)}[face]
    return ImageFont.truetype(str(SYS / file), size, index=idx)

# ---------------------------------------------------------------- images
def load(p, width=1600):
    p = pathlib.Path(p)
    if p.suffix == '.svg':
        d = fitz.open(p); page = d[0]
        pix = page.get_pixmap(matrix=fitz.Matrix(width / page.rect.width, width / page.rect.width), alpha=True)
        im = Image.open(io.BytesIO(pix.tobytes('png'))).convert('RGBA')
        return im
    return Image.open(p).convert('RGBA')

def collage(paths, w=2400, h=1350):
    """a grid of the project's own images, used as its background"""
    n = len(paths); cols = 2 if n <= 4 else 3; rows = (n + cols - 1) // cols
    cw, ch = w // cols, h // rows
    out = Image.new('RGBA', (w, h), (0, 0, 0, 255))
    for i, p in enumerate(paths):
        out.paste(cover(load(p), cw, ch), ((i % cols) * cw, (i // cols) * ch))
    return out

def flat(im, bg):
    b = Image.new('RGBA', im.size, bg + (255,)); b.alpha_composite(im); return b.convert('RGB')

def cover(im, w, h, fx=0.5, fy=0.5):
    r = max(w / im.width, h / im.height)
    im = im.resize((max(w, int(im.width * r + 1)), max(h, int(im.height * r + 1))), Image.LANCZOS)
    x = int((im.width - w) * fx); y = int((im.height - h) * fy)
    return im.crop((x, y, x + w, y + h))

def rgb(h): h = h.lstrip('#'); return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))

def mask_round(size, rad):
    m = Image.new('L', size, 0); ImageDraw.Draw(m).rounded_rectangle((0, 0, size[0] - 1, size[1] - 1), rad, fill=255); return m

def grad(w, h, c, stops, horizontal=True):
    """alpha ramp of colour c; stops = [(pos 0..1, alpha 0..255), ...]"""
    n = w if horizontal else h
    vals = []
    for i in range(n):
        t = i / max(1, n - 1)
        for (p0, a0), (p1, a1) in zip(stops, stops[1:]):
            if p0 <= t <= p1:
                vals.append(int(a0 + (a1 - a0) * (t - p0) / max(1e-6, p1 - p0))); break
        else:
            vals.append(stops[-1][1] if t > stops[-1][0] else stops[0][1])
    line = Image.new('L', (n, 1)); line.putdata(vals)
    a = line.resize((w, h)) if horizontal else line.rotate(-90, expand=True).resize((w, h))
    g = Image.new('RGBA', (w, h), c + (0,)); g.putalpha(a); return g

def window(shot, w, h, dark, accent, focus=(0.0, 0.0)):
    """the project's real screen in a plain window frame, with a soft shadow"""
    bar = u(26)
    fr = Image.new('RGBA', (w, h), (30, 32, 40, 255) if dark else (240, 242, 247, 255))
    d = ImageDraw.Draw(fr)
    for i, c in enumerate([(255, 95, 87), (254, 188, 46), (40, 200, 64)]):
        x = u(14 + i * 16); d.ellipse((x, u(9), x + u(9), u(18)), fill=c)
    fr.paste(cover(shot, w, h - bar, *focus), (0, bar))
    edge = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    ImageDraw.Draw(edge).rounded_rectangle((0, 0, w - 1, h - 1), u(12), outline=(255, 255, 255, 40) if dark else (20, 24, 40, 40), width=max(1, u(1)))
    fr.alpha_composite(edge)
    pad = u(60)
    out = Image.new('RGBA', (w + 2 * pad, h + 2 * pad), (0, 0, 0, 0))
    ImageDraw.Draw(out).rounded_rectangle((pad, pad + u(14), pad + w, pad + h + u(14)), u(14), fill=(0, 0, 0, 150 if dark else 60))
    out = out.filter(ImageFilter.GaussianBlur(u(20)))
    out.paste(fr, (pad, pad), mask_round((w, h), u(12)))
    return out, pad

def sparkle(d, cx, cy, r, col):
    d.polygon([(cx, cy - r), (cx + r * .22, cy - r * .22), (cx + r, cy), (cx + r * .22, cy + r * .22), (cx, cy + r),
               (cx - r * .22, cy + r * .22), (cx - r, cy), (cx - r * .22, cy - r * .22)], fill=col)

def wrap(d, text, f, maxw):
    lines = ['']
    for w in text.split():
        t = (lines[-1] + ' ' + w).strip()
        if lines[-1] and d.textlength(t, font=f) > maxw: lines.append(w)
        else: lines[-1] = t
    return lines

# ---------------------------------------------------------------- one card
def card(c, W=1000, H=560, text_w=380, win=(468, 122, 600), sizes=(19, 56, 27, 18)):
    Wp, Hp = u(W), u(H)
    dark = c['dark']; acc = rgb(c['accent']); base = rgb(c['base'])
    ink = (255, 255, 255) if dark else rgb('#141826'); sub = rgb(c.get('sub', '#d5d9e4' if dark else '#4d5468'))
    # 1. background: the project's own image, blurred and washed in its colour
    bg = flat(collage(c['bg']) if isinstance(c['bg'], list) else load(c['bg']), base)
    bg = cover(bg, Wp, Hp, *c.get('bg_focus', (0.5, 0.5))).filter(ImageFilter.GaussianBlur(u(c.get('blur', 7)))).convert('RGBA')
    bg.alpha_composite(Image.new('RGBA', (Wp, Hp), base + (c.get('wash', 90),)))
    bg.alpha_composite(grad(Wp, Hp, base, [(0, 225), (0.36, 190), (0.62, 30), (1, 0)]))
    glow = Image.new('RGBA', (Wp, Hp), (0, 0, 0, 0))
    ImageDraw.Draw(glow).ellipse((int(Wp * .5), int(-Hp * .4), int(Wp * 1.3), int(Hp * .9)), fill=acc + (70 if dark else 45,))
    bg.alpha_composite(glow.filter(ImageFilter.GaussianBlur(u(110))))
    d = ImageDraw.Draw(bg)
    if c.get('stars'):
        rnd = random.Random(3)
        for _ in range(60):
            x, y = rnd.uniform(0, Wp), rnd.uniform(0, Hp); r = rnd.choice([1, 1, 1.4, 2]) * R
            d.ellipse((x - r, y - r, x + r, y + r), fill=(255, 240, 225, rnd.randint(60, 170)))
    # 2. the real screen, in a window
    shot = flat(load(c['shot'], 2200), (255, 255, 255) if not c.get('shot_dark', dark) else (8, 8, 12))
    if c.get('shot_crop'):
        x0, y0, x1, y1 = c['shot_crop']; shot = shot.crop((int(x0 * shot.width), int(y0 * shot.height), int(x1 * shot.width), int(y1 * shot.height)))
    wx, wy, ww = win
    wh = u(c.get('win_h', H - wy + 60))
    fr, pad = window(shot, u(ww), wh, c.get('shot_dark', dark), acc, c.get('shot_focus', (0.0, 0.0)))
    bg.alpha_composite(fr, (u(wx) - pad, u(wy) - pad))
    # 3. words
    eye_s, title_s, line_s, cta_s = sizes
    d = ImageDraw.Draw(bg)
    x = u(48)
    if c.get('logo'):
        lg = load(c['logo'], 400); lg.thumbnail((u(54), u(54)), Image.LANCZOS); bg.alpha_composite(lg, (x, u(44)))
    room = u(wx - 48 - 26)  # the words stay clear of the window
    while ttf('mono', eye_s).getlength(c['eyebrow'].upper()) + u(20) > room and eye_s > 13: eye_s -= 1
    while ttf(c['font'], title_s).getlength(c['name']) > room and title_s > 30: title_s -= 2
    f_eye, f_title = ttf('mono', eye_s), ttf(c['font'], title_s)
    f_line, f_cta = ttf('inter', line_s), ttf('mono-bold', cta_s)
    lines = wrap(d, c['line'], f_line, min(u(text_w), room))
    lh = u(line_s * 1.32)
    y_line = Hp - u(96) - lh * len(lines)
    y_title = y_line - u(title_s * 1.28) - u(6)
    y_eye = y_title - u(eye_s + 14)
    sparkle(d, x + u(6), y_eye + u(eye_s * .55), u(6), acc)
    d.text((x + u(20), y_eye), c['eyebrow'].upper(), font=f_eye, fill=acc)
    d.text((x - u(2), y_title), c['name'], font=f_title, fill=ink)
    for i, l in enumerate(lines):
        d.text((x, y_line + i * lh), l, font=f_line, fill=sub)
    d.text((x, Hp - u(62)), c['cta'].upper() + '  →', font=f_cta, fill=acc)
    # 4. frame
    out = Image.new('RGBA', (Wp, Hp), (0, 0, 0, 0)); out.paste(bg, (0, 0), mask_round((Wp, Hp), u(22)))
    ImageDraw.Draw(out).rounded_rectangle((0, 0, Wp - 1, Hp - 1), u(22), outline=(255, 255, 255, 28) if dark else (20, 24, 40, 30), width=max(1, u(1)))
    out = out.resize((int(W * 1.2), int(H * 1.2)), Image.LANCZOS)
    out.save(OUT / f"card-{c['slug']}.webp", 'WEBP', quality=88, method=6)
    return out

STORY, GH = 'Read the story', 'View on GitHub'
CARDS = [
    dict(slug='timelab', name='TimeLAB', eyebrow='Web app · team of four · 2026', font='inter-bold', dark=False,
         line="Timetables for a whole school, checked against its rules, approved by people and published to every role.",
         accent='#5b55e8', base='#eef0f8', sub='#4d5468', wash=170, cta=GH,
         bg=TL / 'acceptance/screenshots/ahmed/fr-43-published-version.jpg',
         shot=TL / 'acceptance/screenshots/ahmed/fr-33-builder-budgets.jpg', logo=TL / 'design/system/logo.svg'),
    dict(slug='vesper', name='VESPER', eyebrow='AI · desktop · 2026', font='didot', dark=True,
         line='A desktop AI whose memory outlives every model it runs on.', accent='#e9a27f', base='#04141e', cta=STORY,
         bg=PB / 'vesper/banner-dark.webp', bg_focus=(0.85, 0.5), blur=3, wash=40, shot=PB / 'vesper/island.webp', logo=PB / 'vesper/mark.webp'),
    dict(slug='twinsite', name='TwinSite', eyebrow='NASA Space Apps 2026 · AstroWinners', font='futura', dark=True, stars=True,
         line='Finds places on Earth that resemble a site on Mars or the Moon, and explains every difference.',
         accent='#ff8f4a', base='#0e0a08', cta=GH, bg=TW / 'mars-gale-panorama.jpg', blur=2, wash=70,
         shot=TW / 'explorer-mars.jpg'),
    dict(slug='koinesis', name='KOINESIS', eyebrow='Research · C11 · 2026', font='mono-bold', dark=True,
         line='Eight evolving agents invent a shared code in a noisy signalling game, with no backprop.',
         accent='#5eead4', base='#07080d', cta=GH, bg=KO / 'hero.svg', bg_focus=(0.5, 0.45), blur=2, wash=30, shot=KO / 'results.svg'),
    dict(slug='archonec', name='ARCHONEC', eyebrow='Systems · team PFE', font='futura', dark=True,
         line='An attendance check-in that grew into a whole HR system.', accent='#8b7bff', base='#07080d', cta=STORY,
         bg=PB / 'archonec/ai-center.webp', bg_focus=(0.6, 0.6), blur=2, wash=40, shot=PB / 'archonec/attendance.webp', logo=PB / 'archonec/logo.png'),
    dict(slug='aegis-numen', name='AEGIS / NUMEN', eyebrow='AI · local agents', font='futura', dark=True,
         line='Two generations of an assistant that never leaves the machine.', accent='#7f9cff', base='#060a1e', cta=STORY,
         bg=PB / 'aegis-numen/numen-banner.webp', blur=5, wash=60, shot=PB / 'aegis-numen/numen-banner.webp',
         shot_crop=(0.0, 0.18, 1.0, 0.82), logo=PB / 'aegis-numen/logo.png'),
    dict(slug='noorixis', name='NOORIXIS', eyebrow='AI · multi-agent', font='inter-bold', dark=True,
         line='A marketing department made of AI agents, with a human holding the keys.', accent='#e04ef0', base='#141c3c', cta=STORY,
         bg=[EX / f'noorixis/gen_{k}.png' for k in ('3c47645b', 'ae9df493', 'b343de36', 'da412721', '70e99e36', 'c9d562dc')], blur=3, wash=120, shot=PB / 'noorixis/gate.webp', shot_focus=(0.5, 0.45), logo=PB / 'noorixis/logo.png'),
    dict(slug='software-keys-hq', name='Software Keys HQ', eyebrow='Products · live', font='inter-bold', dark=False,
         line='A licence-key business I co-founded and engineer.', accent='#1d63e0', base='#eaf2fd', sub='#4b5a74', wash=175, cta=STORY,
         bg=PB / 'software-keys-hq/shop.webp', blur=5, shot=PB / 'software-keys-hq/home.webp', logo=PB / 'software-keys-hq/logo.png'),
    dict(slug='accurency', name='Accurency', eyebrow='Vision · 2025', font='futura', dark=True,
         line='Face check-in on an ordinary CPU: my first major project.', accent='#3ddc97', base='#020304', cta=STORY,
         bg=PB / 'accurency/landing.webp', bg_focus=(0.5, 0.5), blur=3, wash=20, shot=EX / 'accurency-s1.png', shot_crop=(0.07, 0.08, 0.93, 1.0), win=(472, 120, 496), win_h=380),
]

# ---------------------------------------------------------------- the PROJECTS label, cut from the Jost glyphs of the old label
def projects_label():
    src = OUT / 'label-projects.svg'
    if src.exists():
        return  # already cut; the old label was removed from the repository after it was cut
    old = (OUT / 'label-sky.svg').read_text()
    d = re.findall(r'<path fill="[^"]+" d="([^"]+)"', old)[-1]
    subs = re.findall(r'M[^M]+', d)

    def extent(sp):
        xs, ys, cmd, nums = [], [], None, []
        for t in re.findall(r'[MLQCHVZ]|-?\d+\.?\d*', sp):
            if t.isalpha():
                cmd = t; continue
            nums.append(float(t))
            if cmd == 'H': xs.append(nums.pop())
            elif cmd == 'V': ys.append(nums.pop())
            elif len(nums) == 2: xs.append(nums[0]); ys.append(nums[1]); nums = []
        return min(xs), max(xs), min(ys), max(ys)

    ext = [extent(sp) for sp in subs]
    # the comma after PROJECTS: a short glyph that hangs below the baseline (y 56)
    comma = min(e[0] for e in ext if e[3] > 57 and e[3] - e[2] < 8)
    keep = [sp for sp, e in zip(subs, ext) if e[1] < comma]
    word = ''.join(keep)
    x0 = min(e[0] for e in ext if e[1] < comma); x1 = max(e[1] for e in ext if e[1] < comma)
    return word, x0, x1

def write_labels():
    res = projects_label()
    if not res:
        return
    word, x0, x1 = res
    w, h = 1600, 90
    tw = x1 - x0; shift = w / 2 - (x0 + tw / 2)
    for ink, line, name in (('#d4b077', '#d4b077', 'label-projects.svg'), ('#7a4a22', '#a8784a', 'label-projects-light.svg')):
        a, b = w / 2 - tw / 2 - 40, w / 2 + tw / 2 + 40
        star = lambda cx: f'<path d="M{cx:.1f} 40 l3 10 l10 3 l-10 3 l-3 10 l-3 -10 l-10 -3 l10 -3 z" fill="#f57e5c" transform="translate(0 -4)"/>'
        (OUT / name).write_text(f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img" aria-label="Projects">
<line x1="{a-260:.1f}" y1="49" x2="{a-14:.1f}" y2="49" stroke="{line}" stroke-opacity=".5"/><line x1="{b+14:.1f}" y1="49" x2="{b+260:.1f}" y2="49" stroke="{line}" stroke-opacity=".5"/>
{star(a)}{star(b)}
<path fill="{ink}" transform="translate({shift:.2f} 0)" d="{word}"/>
</svg>''')

if __name__ == '__main__':
    only = [x for x in args.only.split(',') if x]
    for c in CARDS:
        if only and c['slug'] not in only:
            continue
        if c['slug'] == 'timelab':
            card(c, W=1400, H=560, text_w=470, win=(590, 92, 900), sizes=(19, 64, 26, 18))
        else:
            card(c, win=c.get('win', (468, 122, 600)))
        print('card', c['slug'])
    write_labels()
