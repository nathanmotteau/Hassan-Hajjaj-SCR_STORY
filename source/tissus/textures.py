"""Génère les textures des 4 tissus (couleur, relief, ORM) d'après les photos de Nathan.

Les motifs sont redessinés (aucun pixel des photos n'est réutilisé) :
  natte_bleue    : natte tissée bleu / crème, médaillon fleur et losanges, bords dorés
  natte_noire    : natte noire mouchetée, papillon et fleurs orange
  natte_rose     : natte rose fuchsia, petits losanges rouges en quinconce
  coton_fleuri   : coton imprimé crème, bouquets de roses roses / bordeaux, feuilles bleu nuit

Lancer :  python3 source/tissus/textures.py   (numpy + Pillow)
Sortie : source/tissus/textures/<nom>_{couleur,normale,orm}.jpg  (1024 x 1536)
"""
import math, os
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

W, H = 1024, 1536          # texture finale (tissu 1 m x 1,5 m)
SS = 2                     # sur-échantillonnage pour l'anticrénelage
CW, CH = 8, 6              # taille d'un point de tissage (px, texture finale)
COLS, ROWS = W // CW, H // CH
OUT = os.path.join(os.path.dirname(__file__), 'textures')
rng = np.random.default_rng(27)


# ---------------------------------------------------------------- outils
def canvas(bg=0):
    im = Image.new('L', (W, H), bg)
    return im, ImageDraw.Draw(im)


def ellipse_rot(d, cx, cy, rx, ry, ang, fill, n=48):
    ca, sa = math.cos(ang), math.sin(ang)
    pts = []
    for i in range(n):
        t = 2 * math.pi * i / n
        x, y = rx * math.cos(t), ry * math.sin(t)
        pts.append((cx + x * ca - y * sa, cy + x * sa + y * ca))
    d.polygon(pts, fill=fill)


def leaf(d, cx, cy, length, width, ang, fill, n=24):
    """Feuille en amande, pointue aux deux bouts, axe = ang."""
    ca, sa = math.cos(ang), math.sin(ang)
    pts = []
    for i in range(n + 1):
        t = i / n
        x = (t - 0.5) * length
        y = width * 0.5 * math.sin(math.pi * t) ** 0.8
        pts.append((x, y))
    for i in range(n, -1, -1):
        t = i / n
        x = (t - 0.5) * length
        y = -width * 0.5 * math.sin(math.pi * t) ** 0.8
        pts.append((x, y))
    d.polygon([(cx + x * ca - y * sa, cy + x * sa + y * ca) for x, y in pts], fill=fill)


def sample_cells(im):
    """Lit l'indice de couleur au centre de chaque point de tissage."""
    a = np.asarray(im)
    ys = (np.arange(ROWS) * CH + CH // 2)
    xs = (np.arange(COLS) * CW + CW // 2)
    return a[ys][:, xs]


def smooth(x, a, b):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def save(name, col, height, rough, ao, normal_strength):
    """col (H,W,3) 0..1 sRGB, height/rough/ao (H,W) 0..1, au format sur-échantillonné."""
    os.makedirs(OUT, exist_ok=True)

    def down(a):
        im = Image.fromarray(np.clip(a * 255 + 0.5, 0, 255).astype(np.uint8))
        return im.resize((W, H), Image.LANCZOS)

    down(col).save(f'{OUT}/{name}_couleur.jpg', quality=88, optimize=True)
    # normale (convention OpenGL / glTF : vert = haut)
    h = height.astype(np.float32)
    gx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) * 0.5
    gy = (np.roll(h, -1, 0) - np.roll(h, 1, 0)) * 0.5
    nx, ny, nz = -gx * normal_strength, gy * normal_strength, np.ones_like(h)
    l = np.sqrt(nx * nx + ny * ny + nz * nz)
    n = np.stack([nx / l, ny / l, nz / l], -1) * 0.5 + 0.5
    down(n).save(f'{OUT}/{name}_normale.jpg', quality=92, optimize=True)
    orm = np.stack([ao, rough, np.zeros_like(ao)], -1)
    down(orm).save(f'{OUT}/{name}_orm.jpg', quality=90, optimize=True)
    print('ok', name)


# ---------------------------------------------------- rendu natte tissée
def render_mat(cells, palette, warp_col, gloss=0.36, cell_jitter=0.05, row_jitter=0.035,
               speckle=None):
    """cells (ROWS,COLS) indices -> image tissée sur-échantillonnée.

    Chaque point = une lanière plastique (trame) qui passe par-dessus deux fils de chaîne.
    """
    pal = np.asarray(palette, np.float32) / 255
    cw, ch = CW * SS, CH * SS
    Hs, Ws = H * SS, W * SS
    y = np.arange(Hs)[:, None] + 0.0
    x = np.arange(Ws)[None, :] + 0.0
    ry, rx = (y // ch).astype(int), (x // cw).astype(int)
    fy, fx = (y % ch + 0.5) / ch, (x % cw + 0.5) / cw

    base = pal[cells]                                       # (ROWS,COLS,3)
    var = rng.normal(1, cell_jitter, (ROWS, COLS, 1)) * rng.normal(1, row_jitter, (ROWS, 1, 1))
    if speckle is not None:                                 # fond moucheté (deux lanières mêlées)
        idx, alt, p = speckle
        m = (cells == idx) & (rng.random((ROWS, COLS)) < p)
        base = np.where(m[..., None], np.asarray(alt, np.float32)[None, None] / 255, base)
    base = np.clip(base * var, 0, 1)
    c = base[ry.repeat(Ws, 1), rx.repeat(Hs, 0)]           # (Hs,Ws,3)

    # lanière bombée dans la hauteur, pincée par les fils de chaîne à gauche / droite
    hy = np.sin(np.pi * np.clip(fy, 0, 1)) ** 0.55
    edge = np.minimum(fx, 1 - fx)
    pinch = smooth(edge, 0.0, 0.22)
    h = hy * (0.55 + 0.45 * pinch)
    # fil de chaîne visible dans l'interstice
    warp = (1 - smooth(edge, 0.04, 0.12)) * (1 - smooth(np.abs(fy - 0.5), 0.3, 0.5))
    # fines stries dans la lanière (plastique extrudé)
    stria = 0.04 * np.sin(fy * np.pi * 7 + rx * 0.7)
    shade = 0.62 + 0.45 * h + stria
    col = c * shade[..., None]
    wc = np.asarray(warp_col, np.float32) / 255
    col = col * (1 - warp[..., None] * 0.85) + wc * warp[..., None] * 0.85 * (0.7 + 0.3 * hy[..., None])
    # reflet spéculaire étroit sur le haut de la lanière
    spec = (np.exp(-((fy - 0.38) / 0.12) ** 2) * pinch * 0.10)
    col = np.clip(col + spec[..., None], 0, 1)

    height = np.clip(h * (1 - warp * 0.6) + warp * 0.25, 0, 1)
    rough = np.clip(gloss + (1 - h) * 0.35 + warp * 0.35, 0, 1)
    ao = np.clip(0.45 + 0.55 * h ** 0.7 + warp * 0.2, 0, 1)
    return col, height, rough, ao


# ------------------------------------------------------ 1. natte bleue
def natte_bleue():
    BLEU, NUIT, CREME, OR, ARGENT, GRIS = 0, 1, 2, 3, 4, 5
    pal = [(46, 82, 128), (28, 48, 84), (230, 214, 168), (206, 164, 82), (168, 166, 156), (96, 98, 102)]
    im, d = canvas(BLEU)
    B = 72                                   # largeur des bordures latérales
    L, R = B, W - B
    cx = W / 2
    for rep in range(-1, 3):                 # médaillon tous les 768 px
        cy = rep * 768 + 384
        # treillis crème dans les écoinçons (losanges bleus pointés)
        for yy in range(int(cy - 384), int(cy + 384), 30):
            for xx in range(L, R, 30):
                ox = 15 if ((yy - int(cy - 384)) // 30) % 2 else 0
                px, py = xx + ox, yy
                # dans l'écoinçon = hors du grand losange
                if abs(px - cx) / (R - L) * 2 + abs(py - cy) / 384 > 1.02:
                    d.polygon([(px, py - 15), (px + 15, py), (px, py + 15), (px - 15, py)], fill=CREME)
                    d.polygon([(px, py - 9), (px + 9, py), (px, py + 9), (px - 9, py)], fill=BLEU)
                    d.rectangle([px - 2, py - 2, px + 2, py + 2], fill=CREME)
        # double filet doré du grand losange
        hw, hh = (R - L) / 2, 384
        for off, w, f in ((0, 10, OR), (22, 6, CREME), (40, 5, OR)):
            pts = [(cx, cy - hh + off), (cx + hw - off * 1.2, cy), (cx, cy + hh - off), (cx - hw + off * 1.2, cy)]
            d.line(pts + [pts[0]], fill=f, width=w, joint='curve')
        # petits points crème dans le fond bleu
        for yy in range(int(cy - 330), int(cy + 330), 36):
            for xx in range(L + 30, R - 30, 36):
                ox = 18 if (yy // 36) % 2 else 0
                if abs(xx + ox - cx) / (hw - 70) + abs(yy - cy) / (hh - 70) < 0.95:
                    r = math.hypot(xx + ox - cx, yy - cy)
                    if r > 230:
                        d.ellipse([xx + ox - 4, yy - 5, xx + ox + 4, yy + 5], fill=CREME)
        # fleur centrale : 16 pétales en goutte + œil bleu
        for k in range(16):
            a = k * math.pi / 8
            pr = 118
            ex, ey = cx + math.cos(a) * pr, cy + math.sin(a) * pr * 1.05
            ellipse_rot(d, ex, ey, 92, 34, a, CREME)
        for k in range(16):
            a = k * math.pi / 8
            ex, ey = cx + math.cos(a) * 150, cy + math.sin(a) * 157
            ellipse_rot(d, ex, ey, 14, 7, a, BLEU)
        for k in range(16):                  # filets bleus entre les pétales
            a = k * math.pi / 8 + math.pi / 16
            d.line([(cx + math.cos(a) * 60, cy + math.sin(a) * 63),
                    (cx + math.cos(a) * 215, cy + math.sin(a) * 226)], fill=BLEU, width=9)
        d.ellipse([cx - 52, cy - 52, cx + 52, cy + 52], fill=CREME)
        d.ellipse([cx - 58, cy - 58, cx + 58, cy + 58], outline=BLEU, width=7)
        d.rectangle([cx - 22, cy - 40, cx + 22, cy + 40], fill=OR)
        d.rectangle([cx - 10, cy - 26, cx + 10, cy + 26], fill=ARGENT)
        # gerbes de feuilles au-dessus et au-dessous
        for s in (-1, 1):
            by = cy + s * 285
            for side in (-1, 1):
                leaf(d, cx + side * 62, by, 150, 52, -side * s * 0.9 + (math.pi / 2), CREME)
                leaf(d, cx + side * 120, by + s * 10, 110, 40, side * s * 0.25, CREME)
                leaf(d, cx + side * 62, by, 120, 22, -side * s * 0.9 + (math.pi / 2), BLEU)
            d.ellipse([cx - 22, by - 30, cx + 22, by + 30], fill=CREME)
            d.ellipse([cx - 9, by - 14, cx + 9, by + 14], fill=BLEU)
    # bordures latérales : rayures or / argent / crème / gris
    stripes = [(0, 10, GRIS), (10, 26, ARGENT), (26, 30, GRIS), (30, 40, OR), (40, 46, CREME),
               (46, 54, OR), (54, 60, NUIT), (60, 66, CREME), (66, 72, OR)]
    for a, b, f in stripes:
        d.rectangle([a, 0, b - 1, H], fill=f)
        d.rectangle([W - b, 0, W - a - 1, H], fill=f)
    cells = sample_cells(im)
    col, h, r, ao = render_mat(cells, pal, (40, 52, 74), gloss=0.34,
                               speckle=(BLEU, (36, 64, 104), 0.35))
    save('natte_bleue', col, h, r, ao, 5.0)


# ------------------------------------------------------ 2. natte noire
def natte_noire():
    NOIR, ORANGE, ORANGE2 = 0, 1, 2
    pal = [(30, 29, 30), (240, 118, 26), (214, 96, 20)]
    im, d = canvas(NOIR)

    def fleur(x, y, r):
        for k in range(8):
            a = k * math.pi / 4 + math.pi / 8
            d.ellipse([x + math.cos(a) * r * 0.62 - r * 0.42, y + math.sin(a) * r * 0.62 - r * 0.42,
                       x + math.cos(a) * r * 0.62 + r * 0.42, y + math.sin(a) * r * 0.62 + r * 0.42], fill=ORANGE)
        d.ellipse([x - r * 0.42, y - r * 0.42, x + r * 0.42, y + r * 0.42], fill=NOIR)
        d.ellipse([x - r * 0.28, y - r * 0.28, x + r * 0.28, y + r * 0.28], fill=ORANGE2)

    def rinceau(x, y, s, flip):
        """Tige en S avec feuilles (damas)."""
        pts = []
        for i in range(40):
            t = i / 39
            pts.append((x + flip * s * (0.35 * math.sin(t * 2 * math.pi)), y - s * (t - 0.5) * 1.4))
        d.line(pts, fill=ORANGE, width=int(s * 0.07))
        for t, side in ((0.15, 1), (0.4, -1), (0.65, 1), (0.88, -1)):
            px, py = pts[int(t * 39)]
            leaf(d, px + flip * side * s * 0.16, py, s * 0.42, s * 0.17, -flip * side * 0.7, ORANGE)
        d.ellipse([pts[-1][0] - s * 0.1, pts[-1][1] - s * 0.1, pts[-1][0] + s * 0.1, pts[-1][1] + s * 0.1], fill=ORANGE)

    for rep in range(-1, 3):
        oy = rep * 768
        # papillon central
        cx, cy = W / 2, oy + 430
        for s in (-1, 1):
            ellipse_rot(d, cx + s * 175, cy - 95, 215, 130, s * -0.55, ORANGE)      # aile haute
            ellipse_rot(d, cx + s * 120, cy + 120, 120, 92, s * 0.6, ORANGE)        # aile basse
            # jours dans les ailes
            for (dx, dy, r) in ((235, -150, 34), (150, -70, 30), (285, -60, 24), (95, -165, 22)):
                d.ellipse([cx + s * dx - r, cy + dy - r, cx + s * dx + r, cy + dy + r], fill=NOIR)
                d.ellipse([cx + s * dx - r * 0.45, cy + dy - r * 0.45, cx + s * dx + r * 0.45, cy + dy + r * 0.45], fill=ORANGE2)
            for (dx, dy, r) in ((135, 130, 30), (80, 175, 18)):
                d.ellipse([cx + s * dx - r, cy + dy - r, cx + s * dx + r, cy + dy + r], fill=NOIR)
            # nervure
            d.line([(cx + s * 30, cy - 10), (cx + s * 300, cy - 210)], fill=NOIR, width=8)
            d.line([(cx + s * 30, cy + 20), (cx + s * 170, cy + 190)], fill=NOIR, width=7)
        d.rounded_rectangle([cx - 20, cy - 150, cx + 20, cy + 190], 20, fill=NOIR)
        d.rounded_rectangle([cx - 12, cy - 140, cx + 12, cy + 180], 12, fill=ORANGE2)
        d.line([(cx - 6, cy - 150), (cx - 60, cy - 250)], fill=ORANGE, width=8)
        d.line([(cx + 6, cy - 150), (cx + 60, cy - 250)], fill=ORANGE, width=8)
        # rangée de fleurs en haut, rinceaux sur les côtés
        for fx in (60, 300, 512, 724, 964):
            fleur(fx, oy + 70, 64 if fx != 512 else 54)
        for fx, fl in ((70, 1), (W - 70, -1)):
            rinceau(fx, oy + 430, 300, fl)
            fleur(fx + fl * 40, oy + 640, 46)
        for fx in (250, 774):
            fleur(fx, oy + 690, 40)
    cells = sample_cells(im)
    # fond noir moucheté de gris (deux lanières mêlées), orange légèrement rayé
    col, h, r, ao = render_mat(cells, pal, (22, 20, 20), gloss=0.32,
                               speckle=(NOIR, (98, 96, 94), 0.3), row_jitter=0.05)
    save('natte_noire', col, h, r, ao, 5.0)


# ------------------------------------------------------ 3. natte rose
def natte_rose():
    ROSE, ROUGE, CLAIR = 0, 1, 2
    pal = [(222, 58, 112), (150, 16, 52), (246, 132, 168)]
    im, d = canvas(ROSE)
    # petits losanges en quinconce, motif dense typique des nattes de Salé
    sx, sy = 64, 48
    for j, yy in enumerate(range(0, H + sy, sy)):
        for xx in range(0, W + sx, sx):
            x = xx + (sx // 2 if j % 2 else 0)
            d.polygon([(x, yy - 17), (x + 22, yy), (x, yy + 17), (x - 22, yy)], fill=ROUGE)
            d.polygon([(x, yy - 8), (x + 10, yy), (x, yy + 8), (x - 10, yy)], fill=CLAIR)
            d.rectangle([x - 3, yy - 2, x + 3, yy + 2], fill=ROUGE)
    # bandes horizontales de chevrons tous les ~ 384 px
    for by in range(150, H, 384):
        d.rectangle([0, by - 24, W, by + 24], fill=ROSE)
        for xx in range(0, W + 32, 32):
            d.line([(xx - 16, by + 10), (xx, by - 10), (xx + 16, by + 10)], fill=ROUGE, width=6)
        d.rectangle([0, by - 30, W, by - 25], fill=CLAIR)
        d.rectangle([0, by + 25, W, by + 30], fill=CLAIR)
    cells = sample_cells(im)
    col, h, r, ao = render_mat(cells, pal, (120, 30, 60), gloss=0.36,
                               speckle=(ROSE, (205, 44, 96), 0.4), row_jitter=0.05)
    save('natte_rose', col, h, r, ao, 5.0)


# ------------------------------------------------------ 4. coton fleuri
def coton_fleuri():
    Ws, Hs = W * SS, H * SS
    im = Image.new('RGB', (Ws, Hs), (236, 214, 166))
    d = ImageDraw.Draw(im)
    r2 = np.random.default_rng(4)
    # fines arabesques brun-orangé sur le fond crème
    for _ in range(140):
        x0, y0 = r2.uniform(0, Ws), r2.uniform(0, Hs)
        a0, s = r2.uniform(0, 6.28), r2.uniform(60, 160)
        pts = []
        for i in range(60):
            t = i / 59
            a = a0 + t * 4.5
            rr = s * (1 - t * 0.85)
            pts.append((x0 + math.cos(a) * rr, y0 + math.sin(a) * rr))
        d.line(pts, fill=(196, 120, 64), width=3)
        d.ellipse([pts[-1][0] - 5, pts[-1][1] - 5, pts[-1][0] + 5, pts[-1][1] + 5], fill=(170, 92, 50))

    ROSES = [((226, 150, 158), (190, 98, 114), (250, 214, 214)),
             ((176, 96, 122), (122, 52, 78), (226, 168, 186)),
             ((134, 54, 48), (88, 28, 28), (190, 110, 96)),
             ((236, 176, 170), (204, 120, 124), (252, 230, 224))]
    FEUILLES = [(38, 48, 96), (62, 82, 146), (104, 126, 176), (28, 34, 70)]

    def rose(x, y, r, pal):
        mid, dark, light = pal
        for k in range(10):                                  # pétales extérieurs
            a = k * 0.63 + r2.uniform(-0.2, 0.2)
            ellipse_rot(d, x + math.cos(a) * r * 0.55, y + math.sin(a) * r * 0.55, r * 0.55, r * 0.4, a, dark)
        for k in range(9):
            a = k * 0.7 + 0.3
            ellipse_rot(d, x + math.cos(a) * r * 0.45, y + math.sin(a) * r * 0.45, r * 0.5, r * 0.36, a, mid)
        for layer in range(4):                               # cœur en spirale
            rr = r * (0.55 - layer * 0.12)
            d.ellipse([x - rr, y - rr * 0.9, x + rr, y + rr * 0.9], fill=dark if layer % 2 else mid)
            d.arc([x - rr, y - rr * 0.9, x + rr, y + rr * 0.9], 200 + layer * 30, 340 + layer * 30,
                  fill=light, width=max(2, int(r * 0.07)))
        d.ellipse([x - r * 0.1, y - r * 0.1, x + r * 0.1, y + r * 0.1], fill=dark)

    def bouquet(x, y, s):
        for _ in range(9):
            a = r2.uniform(0, 6.28)
            dd = s * r2.uniform(0.5, 1.15)
            lx, ly = x + math.cos(a) * dd, y + math.sin(a) * dd
            f = FEUILLES[r2.integers(len(FEUILLES))]
            leaf(d, lx, ly, s * r2.uniform(0.7, 1.1), s * r2.uniform(0.25, 0.38), a, f)
            leaf(d, lx, ly, s * 0.6, s * 0.05, a, (150, 168, 206))
        for _ in range(r2.integers(2, 4)):
            ox, oy = r2.normal(0, s * 0.35, 2)
            rose(x + ox, y + oy, s * r2.uniform(0.4, 0.6), ROSES[r2.integers(len(ROSES))])
        for _ in range(5):                                   # boutons
            a = r2.uniform(0, 6.28)
            bx, by = x + math.cos(a) * s * 0.95, y + math.sin(a) * s * 0.95
            pr = ROSES[r2.integers(len(ROSES))]
            d.ellipse([bx - s * 0.12, by - s * 0.12, bx + s * 0.12, by + s * 0.12], fill=pr[1])
            d.ellipse([bx - s * 0.07, by - s * 0.09, bx + s * 0.05, by + s * 0.03], fill=pr[0])

    # semis de bouquets en quinconce irrégulier (répété aux bords pour raccorder)
    pos = []
    for j in range(7):
        for i in range(4):
            pos.append(((i + 0.5 * (j % 2) + r2.uniform(-0.15, 0.15)) * Ws / 4,
                        (j + r2.uniform(-0.2, 0.2)) * Hs / 6, r2.uniform(150, 210)))
    for x, y, s in pos:
        for dx in (-Ws, 0, Ws):
            if -s * 2 < x + dx < Ws + s * 2:
                bouquet(x + dx, y, s)
    # impression légèrement baveuse
    im = im.filter(ImageFilter.GaussianBlur(1.1))
    col = np.asarray(im, np.float32) / 255
    # toile : armure toile fine (période 3 px en texture finale)
    y = np.arange(Hs)[:, None]
    x = np.arange(Ws)[None, :]
    p = 3 * SS
    wx = np.sin(2 * np.pi * x / p) * np.sign(np.sin(np.pi * y / p))
    wy = np.sin(2 * np.pi * y / p) * np.sign(np.sin(np.pi * x / p))
    h = 0.5 + 0.22 * wx + 0.22 * wy
    slub = rng.normal(0, 1, (Hs // 8 + 1, 1)).repeat(8, 0)[:Hs] * 0.012   # irrégularités de fil
    col = np.clip(col * (0.9 + 0.16 * h[..., None] + slub[..., None]), 0, 1)
    rough = np.clip(0.82 + 0.1 * (1 - h), 0, 1)
    ao = np.clip(0.75 + 0.25 * h, 0, 1)
    save('coton_fleuri', col, h, rough, ao, 2.0)


if __name__ == '__main__':
    natte_bleue(); natte_noire(); natte_rose(); coton_fleuri()
