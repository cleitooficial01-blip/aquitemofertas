"""Gera os assets do site "Divas dos Achadinhos" a partir do HTML de referencia.

Entrada (pasta "Nova pasta (25)"):
  divas-dos-achadinhos-identico (3).html

O HTML de referencia traz 4 imagens embutidas em base64:
  0 -> parte 1 (hero + 3 cards de produto + botao VIP verde)   941x1672
  1 -> recorte do botao verde "QUERO ENTRAR NO GRUPO VIP"       907x205
  2 -> parte 2 (porque fazer parte, categorias, depoimento)     941x1671
  3 -> parte 3 (duvidas frequentes, dicas, rodape)              941x1672

Saida em assets/:
  divas-1.png / .webp    divas-2.png / .webp    divas-3.png / .webp
  botao-vip.png / .webp  recorte do CTA verde, pronto para sobrepor
  og.png / og.webp       preview social 1200x630 (crop do topo da parte 1)
  favicon.png            coroa do topo da arte

O recorte do botao e regerado a partir da propria parte 1 (crop exato do
retangulo que o CSS posiciona), para que a sobreposicao do link fique
pixel-identica a arte original, sem costura visivel.

Uso: python -I make_assets.py
"""

import base64
import io
import os
import re
import sys

from PIL import Image

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

ROOT = os.path.dirname(os.path.abspath(__file__))
SRC = r"C:\Users\User\Desktop\Nova pasta (25)"
DEST = os.path.join(ROOT, "assets")

SOURCE_HTML = os.path.join(SRC, "divas-dos-achadinhos-identico (3).html")

# Retangulo do CTA verde dentro da parte 1, em fracao da imagem.
# Precisa casar com o CSS do index.html (.btn).
BTN_RECT = (0.0149, 0.7398, 0.9639, 0.1226)  # left, top, width, height

NAMES = ["divas-1", "botao-vip", "divas-2", "divas-3"]


def save(img, name, webp_quality=88):
    png = os.path.join(DEST, name + ".png")
    webp = os.path.join(DEST, name + ".webp")
    img.save(png, "PNG", optimize=True)
    img.save(webp, "WEBP", quality=webp_quality, method=6)
    print("%-10s %dx%d  png=%d B  webp=%d B" % (
        name, img.width, img.height,
        os.path.getsize(png), os.path.getsize(webp)))


def build_og(parte1):
    W, H = 1200, 630
    # Recorte do topo da parte 1: cabe a faixa "DIVAS DOS ACHADINHOS" + hero.
    altura = round(parte1.width * H / W)
    og = parte1.crop((0, 0, parte1.width, altura)).resize((W, H), Image.LANCZOS)
    og.save(os.path.join(DEST, "og.png"), "PNG", optimize=True)
    og.save(os.path.join(DEST, "og.webp"), "WEBP", quality=88, method=6)
    print("og         %dx%d" % (W, H))


def build_favicon(parte1):
    coroa = parte1.crop((10, 0, 190, 110)).resize((180, 110), Image.LANCZOS)
    coroa.save(os.path.join(DEST, "favicon.png"), "PNG", optimize=True)
    print("favicon    %dx%d" % (coroa.width, coroa.height))


def main():
    if not os.path.isfile(SOURCE_HTML):
        print("ERRO: HTML de referencia nao encontrado:")
        print("       %s" % SOURCE_HTML)
        return 1

    os.makedirs(DEST, exist_ok=True)

    with open(SOURCE_HTML, "r", encoding="utf-8") as fh:
        html = fh.read()

    blobs = re.findall(r"data:image/([a-z]+);base64,([A-Za-z0-9+/=]+)", html)
    if len(blobs) != 4:
        print("ERRO: esperado 4 imagens embutidas, encontrei %d" % len(blobs))
        return 1

    partes = {}
    for nome, (_ext, b64) in zip(NAMES, blobs):
        img = Image.open(io.BytesIO(base64.b64decode(b64))).convert("RGB")
        partes[nome] = img

    # Partes 1, 2 e 3 vao diretas para o site.
    for nome in ("divas-1", "divas-2", "divas-3"):
        save(partes[nome], nome)

    # O CTA verde e recortado da propria parte 1, no retangulo que o CSS
    # posiciona, para a sobreposicao ficar sem costura.
    p1 = partes["divas-1"]
    l, t, w, h = BTN_RECT
    x = round(l * p1.width)
    y = round(t * p1.height)
    cw = round(w * p1.width)
    ch = round(h * p1.height)
    save(p1.crop((x, y, x + cw, y + ch)), "botao-vip", webp_quality=90)

    build_og(p1)
    build_favicon(p1)
    return 0


if __name__ == "__main__":
    sys.exit(main())
