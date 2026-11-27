"""Otimiza as imagens do site "Aqui Tem Ofertas" para web.

Antes, este script gerava o logo, o mascote e o avatar a partir dos PNGs
originais. Como as artes mudaram (hero com "Aqui tem Ofertas" + foto da moça +
nova arte da seção de confiança), a geração passou a morar em `make_assets.py`,
que corta os fundos, recorta o círculo da arte da seção de confiança e monta a
imagem OG.

Este arquivo foi mantido apenas como ponto de entrada compatível: chama o
`make_assets.py` e delega tudo a ele.

Uso: python -I optimize_images.py
"""

import importlib.util
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))

# `python -I` isola o sys.path, entao o import normal nao acha o modulo vizinho.
spec = importlib.util.spec_from_file_location(
    "make_assets", os.path.join(HERE, "make_assets.py")
)
make_assets = importlib.util.module_from_spec(spec)
spec.loader.exec_module(make_assets)

if __name__ == "__main__":
    sys.exit(make_assets.main())
