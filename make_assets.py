"""Gera os assets do site "Divas dos Achadinhos" a partir do HTML de referencia.

Entrada (pasta "Nova pasta (26)"):
  divas-dos-achadinhos-identico (5).html

O HTML de referencia traz 4 imagens embutidas em base64:
  0 -> parte 1 (hero + 3 cards de produto + botao VIP verde)   941x1672
  1 -> botao verde "QUERO ENTRAR NO GRUPO VIP" com alpha        927x223
  2 -> parte 2 (porque fazer parte, categorias, depoimento)     941x1671
  3 -> parte 3 (duvidas frequentes, dicas, rodape)              941x1672

Saida em assets/:
  divas-1.png / .webp    divas-2.png / .webp    divas-3.png / .webp
  botao-vip.png / .webp  CTA verde com canal alpha (o "dedo" clicavel
                         transborda o pilula, por isso o PNG tem alpha)
  og.png / og.webp       preview social 1200x630 (crop do topo da parte 1)
  favicon.png            coroa do topo da arte

O CTA verde e um PNG transparente que cobre exatamente o retangulo
`left 1.49% / top 73.98% / 98.51% / 13.34%` da parte 1. O CSS do index.html
deve usar esses mesmos numeros.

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
SRC = r"C:\Users\User\Desktop\Nova pasta (26)"
DEST = os.path.join(ROOT, "assets")

SOURCE_HTML = os.path.join(SRC, "divas-dos-achadinhos-identico (5).html")

# Retangulo do CTA verde dentro da parte 1, em fracao da imagem.
# Precisa casar com o CSS do index.html (.btn).
BTN_RECT = (0.0149, 0.7398, 0.9851, 0.1334)  # left, top, width, height

NAMES = ["divas-1", "botao-vip", "divas-2", "divas-3"]


def save(img, name, webp_quality=88):
    png = os.path.join(DEST, name + ".png")
    webp = os.path.join(DEST, name + ".webp")
    img.save(png, "PNG", optimize=True)
    img.save(webp, "WEBP", quality=webp_quality, method=6)
    print("%-10s %dx%d  png=%d B  webp=%d B" % (
        name, img.width, img.height,
        os.path.getsize(png), os.path.getsize(webp)))


def save_rgba(img, name, webp_quality=90):
    """Salva preservando o canal alpha (botao com 'dedo' clicavel)."""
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
        img = Image.open(io.BytesIO(base64.b64decode(b64)))
        partes[nome] = img

    # Partes 1, 2 e 3 vao diretas para o site.
    for nome in ("divas-1", "divas-2", "divas-3"):
        save(partes[nome].convert("RGB"), nome)

    # O CTA verde ja vem como PNG transparente no HTML de referencia: o
    # "dedo" clicavel transborda a pilula e precisa do canal alpha.
    save_rgba(partes["botao-vip"].convert("RGBA"), "botao-vip")

    build_og(partes["divas-1"].convert("RGB"))
    build_favicon(partes["divas-1"].convert("RGB"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
