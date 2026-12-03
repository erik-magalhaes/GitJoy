#!/usr/bin/env python3
"""Imagem do 2º post do LinkedIn (3/dez/2026): a dinâmica "Kaizen do Café" (Coffee Rush + ficha de medição + A3).
Mesa de madeira vista de cima com as folhas OFICIAIS do kit (dinamica-kaizen/out/pagina_4 e 5, rode antes
`python3 dinamica-kaizen/gerar_pdf.py`), os componentes e a caixa oficiais da Galápagos (coffee-reels/assets) e um
título curto. Nada de resultado inventado: a ficha e o A3 vão em branco.

    python3 kaizen.py      # out/kaizen_linkedin.jpg (1200x1500, 4:5)
"""
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

ROOT = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(ROOT)
sys.path.insert(0, os.path.join(REPO, "assinatura-reels"))
from estilo import MARROM, AMARELO, BRANCO, lilita, fig, logo  # noqa: E402

W, H = 1200, 1500
KIT = os.path.join(REPO, "dinamica-kaizen", "out")
CR = os.path.join(REPO, "coffee-reels", "assets")
OUT = os.path.join(ROOT, "out")


def mesa(semente=5):
    rng = np.random.default_rng(semente)
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    larg = 240
    tab = (xx // larg).astype(int)
    off = rng.uniform(0, 100, 12)
    var = rng.uniform(0.92, 1.06, 12)
    veio = np.sin((yy * 0.010 + np.sin(yy * 0.0035 + off[tab]) * 3.2 + (xx % larg) * 0.07) * 2.0)
    veio2 = np.sin(yy * 0.045 + (xx % larg) * 0.27 + off[tab])
    lum = var[tab] * (0.93 + 0.05 * veio + 0.02 * veio2)
    img = np.array([176, 122, 80], np.float32)[None, None] * lum[..., None]
    img[(xx % larg) < 3] *= 0.62
    yv = np.linspace(-1, 1, H)[:, None]
    xv = np.linspace(-1, 1, W)[None, :]
    img *= (1.07 - 0.36 * (xv ** 2 + (yv * 0.85) ** 2) ** 1.1)[..., None]
    return Image.fromarray(np.clip(img, 0, 255).astype(np.uint8), "RGB").convert("RGBA")


def pousa(img, im, cx, cy, larg, rot=0.0, sombra=(10, 16, 18, 120)):
    """Cola `im` (RGBA) centrado em (cx, cy) com largura `larg`, girado, com sombra suave embaixo."""
    im = im.convert("RGBA")
    im = im.resize((larg, int(im.height * larg / im.width)), Image.LANCZOS)
    im = im.rotate(rot, Image.BICUBIC, expand=True)
    dx, dy, blur, a = sombra
    sh = Image.new("RGBA", (im.width + 4 * blur, im.height + 4 * blur), (0, 0, 0, 0))
    alfa = im.split()[3].point(lambda v: v * a // 255)
    sh.paste((20, 10, 0, 255), (2 * blur, 2 * blur), alfa)
    sh = sh.filter(ImageFilter.GaussianBlur(blur))
    img.alpha_composite(sh, (int(cx - sh.width / 2 + dx), int(cy - sh.height / 2 + dy)))
    img.alpha_composite(im, (int(cx - im.width / 2), int(cy - im.height / 2)))


def folha(nome, corte=None):
    im = Image.open(os.path.join(KIT, nome)).convert("RGB")
    if corte:
        im = im.crop(corte)
    return im.convert("RGBA")


def main():
    os.makedirs(OUT, exist_ok=True)
    img = mesa()
    # A3 (paisagem) e a ficha de medição (retrato, sem o rodapé vazio)
    a3 = folha("pagina_5.png")
    fi = folha("pagina_4.png")
    fi = fi.crop((0, 0, fi.width, int(fi.height * 0.83)))
    pousa(img, a3, 690, 520, 880, -3)
    pousa(img, fi, 290, 760, 440, 6)
    # componentes oficiais e a caixa
    comp = Image.open(os.path.join(CR, "componentes.png"))
    pousa(img, comp, 590, 1175, 1040, 0, (6, 10, 10, 110))
    caixa = Image.open(os.path.join(CR, "caixa.png"))
    pousa(img, caixa, 1015, 1000, 270, -8)
    # título
    d = ImageDraw.Draw(img)
    t1, t2 = "JOGA. MEDE. MELHORA.", "JOGA DE NOVO."
    for txt, y, s, cor in ((t1, 80, 74, BRANCO), (t2, 160, 74, AMARELO)):
        f = lilita(s)
        d.text((W / 2 + 5, y + 6), txt, font=f, fill=(40, 22, 10), anchor="mm")
        d.text((W / 2, y), txt, font=f, fill=cor, anchor="mm", stroke_width=5, stroke_fill=MARROM)
    img.convert("RGB").save(os.path.join(OUT, "kaizen_linkedin.jpg"), quality=93)
    print(os.path.join(OUT, "kaizen_linkedin.jpg"))


if __name__ == "__main__":
    main()
