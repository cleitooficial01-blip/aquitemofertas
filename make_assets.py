"""Gera os assets do hero a partir das duas artes fornecidas.

Entrada (pasta "Nova pasta (6)"):
  4920240021369982608.jpg  -> "Aqui tem Ofertas"  (lado esquerdo)
  4920240021369982607.jpg  -> foto da moça         (lado direito)

Saida em assets/:
  ofertas.png / ofertas.webp    logo sem fundo branco, cantos alpha
  moca.png    / moca.webp       tile da moça, cantos arredondados
  og.png      / og.webp         preview social 1200x630

Uso: python -I make_assets.py
"""

import os
import sys
from collections import deque

from PIL import Image, ImageDraw

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

ROOT = os.path.dirname(os.path.abspath(__file__))
SRC = r"C:\Users\User\Desktop\Nova pasta (6)"
DEST = os.path.join(ROOT, "assets")

LOGO_SRC = os.path.join(SRC, "4920240021369982608.jpg")
MOCA_SRC = os.path.join(SRC, "4920240021369982607.jpg")

MASCOTE_SRC = r"C:\Users\User\Desktop\Nova pasta (7)\4922491821183667549.jpg"
MASCOTE_W, MASCOTE_H = 760, 755


def near_white(px, thresh=26):
    r, g, b = px[0], px[1], px[2]
    return min(r, g, b) > 238 and (max(r, g, b) - min(r, g, b)) < thresh


def remove_border_white(im, thresh=26):
    """Flood fill a partir das bordas: apaga so o branco alcancavel pelo
    exterior. Detalhes brancos fechados (ex.: corpo do megafone) ficam."""
    im = im.convert("RGB")
    w, h = im.size
    px = im.load()

    mask = bytearray(w * h)
    queue = deque()

    def push(x, y):
        i = y * w + x
        if not mask[i] and near_white(px[x, y], thresh):
            mask[i] = 1
            queue.append((x, y))

    for x in range(w):
        push(x, 0)
        push(x, h - 1)
    for y in range(h):
        push(0, y)
        push(w - 1, y)

    while queue:
        x, y = queue.popleft()
        if x > 0:
            push(x - 1, y)
        if x < w - 1:
            push(x + 1, y)
        if y > 0:
            push(x, y - 1)
        if y < h - 1:
            push(x, y + 1)

    out = im.convert("RGBA")
    data = bytearray(out.tobytes())
    for i, filled in enumerate(mask):
        if filled:
            data[i * 4 + 3] = 0
    return Image.frombytes("RGBA", (w, h), bytes(data))


def rounded_corners(im, radius):
    im = im.convert("RGBA")
    w, h = im.size
    mask = Image.new("L", (w, h), 0)
    ImageDraw.Draw(mask).rounded_rectangle([0, 0, w - 1, h - 1], radius=radius, fill=255)
    im.putalpha(mask)
    return im


def trim(im, pad=4):
    bbox = im.getbbox()
    if not bbox:
        return im
    l, t, r, b = bbox
    l = max(0, l - pad)
    t = max(0, t - pad)
    r = min(im.width, r + pad)
    b = min(im.height, b + pad)
    return im.crop((l, t, r, b))


def resize_width(im, max_w):
    if im.width <= max_w:
        return im
    ratio = max_w / float(im.width)
    return im.resize((max_w, int(round(im.height * ratio))), Image.LANCZOS)


def save(im, name, max_w):
    im = resize_width(im, max_w)
    png = os.path.join(DEST, name + ".png")
    im.save(png, "PNG", optimize=True)
    im.save(os.path.join(DEST, name + ".webp"), "WEBP", quality=88, method=6)
    print("%-10s %dx%d  png=%d B" % (name, im.width, im.height, os.path.getsize(png)))
    return im


def circle_mask(im, cx, cy, r, feather=1.0):
    """Mascara alpha circular: fora do circulo fica transparente."""
    w, h = im.size
    mask = Image.new("L", (w, h), 0)
    px = mask.load()
    inner = r - feather
    outer = r + feather
    for y in range(h):
        dy = y - cy
        for x in range(w):
            dx = x - cx
            d = (dx * dx + dy * dy) ** 0.5
            if d <= inner:
                px[x, y] = 255
            elif d >= outer:
                px[x, y] = 0
            else:
                px[x, y] = int(255 * (outer - d) / (outer - inner))
    return mask


def build_mascote():
    """A arte da pasta 'Nova pasta (7)' e um circulo sobre fundo amarelo.

    Recorta o circulo (alpha fora) e reescala para as mesmas dimensoes do
    mascote anterior, para o HTML nao precisar mudar.
    """
    src = Image.open(MASCOTE_SRC).convert("RGB")
    w, h = src.size

    # localiza o circulo escuro pelo anel de contorno
    px = src.load()
    xs, ys = [], []
    for y in range(h):
        for x in range(w):
            r, g, b = px[x, y]
            if r < 130 and g < 130 and b < 130 and abs(r - g) < 50 and abs(g - b) < 50:
                xs.append(x)
                ys.append(y)
    x0, x1 = min(xs), max(xs)
    y0, y1 = min(ys), max(ys)
    cx, cy = (x0 + x1) / 2.0, (y0 + y1) / 2.0
    r = min(x1 - x0, y1 - y0) / 2.0
    print("circulo detectado: cx=%.1f cy=%.1f r=%.1f" % (cx, cy, r))

    out = src.convert("RGBA")
    out.putalpha(circle_mask(src, cx, cy, r))

    # recorte pela bounding box do circulo, mantendo proporcao
    box = (int(cx - r), int(cy - r), int(cx + r), int(cy + r))
    out = out.crop(box)

    out = out.resize((MASCOTE_W, MASCOTE_H), Image.LANCZOS)
    out.save(os.path.join(DEST, "mascote.png"), "PNG", optimize=True)
    out.save(os.path.join(DEST, "mascote.webp"), "WEBP", quality=88, method=6)
    print("%-10s %dx%d  png=%d B" % ("mascote", out.width, out.height,
                                     os.path.getsize(os.path.join(DEST, "mascote.png"))))
    return out


def build_og(logo, moca):
    W, H = 1200, 630
    bg = Image.new("RGB", (W, H), (255, 244, 214))
    d = ImageDraw.Draw(bg)
    for i in range(0, W + H, 40):
        d.line([(i, 0), (i - H, H)], fill=(255, 233, 174), width=18)

    logo = logo.copy()
    logo.thumbnail((560, 560), Image.LANCZOS)
    bg.paste(logo, (60, (H - logo.height) // 2), logo)

    moca = moca.copy()
    moca.thumbnail((520, 520), Image.LANCZOS)
    bg.paste(moca, (W - moca.width - 40, (H - moca.height) // 2), moca)

    bg.save(os.path.join(DEST, "og.png"), "PNG", optimize=True)
    bg.save(os.path.join(DEST, "og.webp"), "WEBP", quality=88, method=6)
    print("og         %dx%d" % (W, H))


def main():
    os.makedirs(DEST, exist_ok=True)

    logo = remove_border_white(Image.open(LOGO_SRC))
    logo = trim(logo)
    logo = save(logo, "ofertas", 700)

    moca = Image.open(MOCA_SRC).convert("RGB")
    moca = rounded_corners(moca, 56)
    moca = save(moca, "moca", 760)

    build_mascote()

    build_og(logo, moca)


if __name__ == "__main__":
    main()
