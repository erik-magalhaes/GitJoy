#!/usr/bin/env python3
"""Story 1080x1920 explicando os COMBOS com espaço para o adesivo de link (6/dez/2026, pedido dela: "uma página
explicando os combos pra eu colocar o link... pro stories"). Visual do encarte (divulga.py): raios amarelos, faixa
vermelha. 3 tipos de desconto em blocos com as caixas, linha de "como funciona" e "escolhe o seu aqui:" + seta com o
espaço LIVRE do adesivo (y ≈ 1650–1790).

    /usr/bin/python3 story_explica.py     # out/divulga/story_explica.png
"""
import os

from PIL import ImageDraw

import divulga as DV
from combos import E, MAR, PET, AMA, BR

W, H = 1080, 1920
VERM = DV.VERM


def bloco(selo, cor, titulo, jogos, slugs, y, img):
    w, h = 980, 270
    b = E.bloco(w, h, BR, raio=34, ow=6, sombra=10).copy()
    d = ImageDraw.Draw(b)
    cx = DV.caixas(slugs, 380, 215)
    b.alpha_composite(cx, (int(230 - cx.width / 2), int(h / 2 - cx.height / 2)))
    d.text((690, 75), titulo, font=E.lilita(46), fill=MAR, anchor="mm")
    y0 = 128
    for ln in jogos:
        d.text((690, y0), ln, font=E.fig(29, 800), fill=PET, anchor="mm")
        y0 += 40
    E.cola(img, b, W / 2, y, 0, 1, 1)


def seta():
    from PIL import Image
    s = Image.new("RGBA", (120, 140), (0, 0, 0, 0))
    d = ImageDraw.Draw(s)
    pts = [(42, 0), (78, 0), (78, 70), (112, 70), (60, 136), (8, 70), (42, 70)]
    d.polygon(pts, fill=AMA)
    d.line(pts + [pts[0]], fill=MAR, width=6)
    return s


def fundo():
    """Mesmo laranja das fotos/artes do site (combos.LARANJA_SITE), mais claro no meio (pedido dela, 6/dez)."""
    import numpy as np
    from PIL import Image
    import combos as C
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    r = np.sqrt(((xx - W / 2) / (W * 0.9)) ** 2 + ((yy - H * 0.5) / (H * 0.7)) ** 2)
    luz = np.clip(1 - r, 0, 1)[..., None]
    img = np.array(C.LARANJA_SITE, np.float32) * (0.9 + 0.17 * luz)
    return Image.fromarray(np.clip(img, 0, 255).astype(np.uint8)).convert("RGBA")


def main():
    img = fundo()
    DV.faixa_topo(img, y=110)
    E.cola(img, E.titulo("COMO FUNCIONAM\nOS COMBOS?", 92, BR), W / 2, 362, -2, 1, 1)
    E.cola(img, E.pilula("jogos que combinam, alugados juntos com desconto", 31, PET, BR), W / 2, 497, 1, 1, 1)
    bloco("3 POR\n1!", VERM, "3 PELO PREÇO DE 1", ["Linha Micro da PaperGames", "(as caixinhas em trio)"],
          ["o-que-o-que", "duo-regna", "qui-quitanda"], 670, img)
    bloco("-50%\nEXP.", PET, "EXPANSÃO PELA METADE", ["Final Girl · Marvel United", "X-Men · Dungeon Fighter",
                                                       "Convidados · Faz ou Bebe"],
          ["final-girl", "final-girl-the-happy-trails-horror"], 965, img)
    bloco("3 POR\n2!", VERM, "3 PELO PREÇO DE 2", ["Festa Hitster", "(as 3 edições juntas)"],
          ["hitster", "hitster-lado-b", "hitster-verao"], 1260, img)
    E.cola(img, E.pilula("ATÉ 66% OFF · retire em Mauá ou receba em casa", 30, AMA, MAR, fonte_titulo=False),
           W / 2, 1430, -1, 1, 1)
    E.cola(img, E.pilula("escolhe o seu aqui:", 44, BR, MAR), W / 2, 1520, 0, 1, 1)
    E.cola(img, seta(), W / 2, 1595, 0, 0.55, 1)   # adesivo de link logo abaixo: y ≈ 1650–1790
    return img


if __name__ == "__main__":
    out = os.path.join(DV.OUT, "story_explica.png")
    main().convert("RGB").save(out)
    print(out)
