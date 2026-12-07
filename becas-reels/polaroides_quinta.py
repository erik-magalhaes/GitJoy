#!/usr/bin/env python3
"""Vídeo de Stories "RESERVAS SÓ ATÉ QUINTA!" com POLAROIDES do evento (7/dez/2026, pedido dela: "vou turbinar; uns
pedacinhos do evento, jogo, comidinha, várias polaroids, bem chamativo").
Polaroides caem uma por cima da outra na batida (cada uma com um trechinho em movimento ou foto do dia 20/11 e do café,
legenda à mão), no vermelho de Natal com guarda-chuvinhas. Música própria (`sons.musica_pop`): música com direitos
impede de turbinar.

DUAS versões (o Instagram NÃO turbina Story com adesivo de link; o anúncio usa o BOTÃO no pé da tela):
  --turbinar : nada importante abaixo de y≈1560 nem acima de y≈250; "reserve pelo botão aqui embaixo"
  (padrão)   : "garanta sua vaga aqui:" + seta e espaço do adesivo de link (y≈1640–1780)

    /usr/bin/python3 polaroides_quinta.py [--turbinar]   # out/polaroides_{turbinar,link}_{com_som,para_musica}_final.mp4
"""
import math
import os
import random
import sys
from functools import lru_cache

from PIL import Image, ImageDraw, ImageFont, ImageOps

import domingo as D
import domingo_festa as DF
import kit as K
import sons as S
from tarde import E, W, H, MAR, PET, AMA, BR
from motor import FPS

ROOT = os.path.dirname(os.path.abspath(__file__))
TURBINAR = "--turbinar" in sys.argv
NOME = "polaroides_" + ("turbinar" if TURBINAR else "link")
B = 60 / 118
VERDE = (24, 110, 66)
CAVEAT = os.path.join(ROOT, "..", "tikal-reels", "assets", "fonts", "Caveat.ttf")
N20 = os.path.join(ROOT, "brutos", "nov20")
# (cena do domingo_festa ou foto, legenda à mão)
POLAS = [
    (0, "mesas cheias!"),
    (os.path.join(N20, "20261120_151849.jpg"), "Cores com Dicas"),
    (3, "café + docinho"),
    (2, "salão cheio"),
    (os.path.join(N20, "20261120_151917.jpg"), "Hot Streak"),
    (5, "lanchinho na mesa"),
    (6, "muita risada"),
    (os.path.join(N20, "20261120_151926.jpg"), "Marrakech"),
    (1, "no Beca’s Café"),
    (7, "gente nova em cada mesa"),
    (os.path.join(N20, "IMG_194900.jpg"), "a gente ensina tudo!"),
]
T0 = B            # 1ª polaroide
PASSO = 2 * B     # uma a cada 2 batidas
T_FIM_POLAS = T0 + PASSO * len(POLAS)
DUR = 32 * B   # 8 compassos: a trilha de Natal fecha a frase no fim (antes: T_FIM_POLAS + 6 batidas)
PW, PH = 560, 700   # foto dentro da polaroide (cabe a 720x962 com recorte leve)
random.seed(4)
POSE = [(540 + random.uniform(-90, 90), 915 + random.uniform(-30, 30), random.uniform(-11, 11)) for _ in POLAS]


@lru_cache(None)
def foto_fixa(path):
    im = ImageOps.exif_transpose(Image.open(path)).convert("RGB")
    if "IMG_1949" in path:
        im = ImageOps.mirror(im)   # selfie espelhada
    return ImageOps.fit(im, (PW, PH), Image.LANCZOS, centering=(0.5, 0.42)).convert("RGBA")


def conteudo(k, u):
    src, _ = POLAS[k]
    if isinstance(src, str):
        return foto_fixa(src)
    im = DF.foto(src, min(u, DF.CENAS[src][3] - 0.05))
    return ImageOps.fit(im, (PW, PH), Image.LANCZOS, centering=(0.5, 0.45))


@lru_cache(None)
def moldura(k):
    m, base = 26, 118
    w, h = PW + 2 * m, PH + m + base
    im = Image.new("RGBA", (w + 30, h + 30), (0, 0, 0, 0))
    sh = Image.new("RGBA", im.size, (0, 0, 0, 0))
    ImageDraw.Draw(sh).rectangle((16, 20, w + 16, h + 20), fill=(40, 10, 10, 150))
    from PIL import ImageFilter
    im.alpha_composite(sh.filter(ImageFilter.GaussianBlur(9)))
    d = ImageDraw.Draw(im)
    d.rectangle((0, 0, w - 1, h - 1), fill=(253, 250, 243), outline=(205, 195, 180), width=2)
    f = ImageFont.truetype(CAVEAT, 64)
    f.set_variation_by_axes([700]) if hasattr(f, "set_variation_by_axes") else None
    d.text((w / 2, PH + m + base / 2), POLAS[k][1], font=f, fill=(35, 40, 90), anchor="mm")
    return im


def polaroide(k, u):
    im = moldura(k).copy()
    im.paste(conteudo(k, u).convert("RGB"), (26, 26))
    return im


def cola(img, im, cx, cy, rot, esc):
    if esc <= 0.01:
        return
    im = im.resize((int(im.width * esc), int(im.height * esc)), Image.BICUBIC).rotate(rot, expand=True,
                                                                                    resample=Image.BICUBIC)
    img.alpha_composite(im, (int(cx - im.width / 2), int(cy - im.height / 2)))


def seta():
    s = Image.new("RGBA", (120, 140), (0, 0, 0, 0))
    d = ImageDraw.Draw(s)
    pts = [(42, 0), (78, 0), (78, 70), (112, 70), (60, 136), (8, 70), (42, 70)]
    d.polygon(pts, fill=AMA)
    d.line(pts + [pts[0]], fill=MAR, width=6)
    return s


SETA = seta()


def quadro(t):
    img = D.fundo(t)
    # pilha de polaroides (as anteriores ficam, a nova cai por cima)
    ESC = 0.8
    for k in range(len(POLAS)):
        t0 = T0 + k * PASSO
        if t < t0:
            break
        u = t - t0
        cx, cy, rot = POSE[k]
        if u < 0.22:   # cai de cima, grande, e assenta
            a = u / 0.22
            e = ESC * (1.5 - 0.5 * a)
            cy = cy - 260 * (1 - a) ** 2
            rot = rot + 18 * (1 - a)
        else:
            e = ESC * (1 + 0.03 * max(0, 1 - (u - 0.22) / 0.15))
        cola(img, polaroide(k, u), cx, cy, rot, e)
    # título fixo (gancho já no 1º quadro)
    pul = 1 + 0.03 * abs(math.sin(math.pi * t / B))
    E.cola(img, E.pilula("DOMINGO DE JOGOS · ESPECIAL DE NATAL", 32, VERDE, BR, fonte_titulo=True), W / 2, 300, 1, 1, 1)
    E.cola(img, E.titulo("RESERVAS SÓ\nATÉ QUINTA!", 108, AMA), W / 2, 445, -2, pul, 1)
    # informações embaixo (entram depois da 2ª polaroide)
    if t > T0 + PASSO:
        a = min(1, (t - T0 - PASSO) / 0.25)
        E.cola(img, E.pilula("DOMINGO, 13/12 · 13H ÀS 19H · BECA’S CAFÉ", 40, BR, MAR, fonte_titulo=True),
               W / 2, 1345, -1, 0.6 + 0.4 * a, 1)
        E.cola(img, E.pilula("R$ 40 · R$ 25 VIRAM CONSUMAÇÃO", 38, AMA, MAR, fonte_titulo=True), W / 2, 1425, 1,
               0.6 + 0.4 * a, 1)
        E.cola(img, E.pilula("TEM PRÊMIO NO DESAFIO HITSTER!", 36, PET, BR, fonte_titulo=True), W / 2, 1500, -1,
               0.6 + 0.4 * a, 1)
    dy = 10 * abs(math.sin(math.pi * t / B))
    if TURBINAR:   # o botão do anúncio fica no pé da tela: a frase aponta pra ele, sem ocupar a área dele
        E.cola(img, E.pilula("RESERVE NO BOTÃO AQUI EMBAIXO", 40, AMA, MAR, fonte_titulo=True), W / 2, 1580, 0, 1, 1)
    else:
        E.cola(img, E.pilula("garanta sua vaga aqui:", 44, BR, MAR), W / 2, 1585, 0, 1, 1)
        E.cola(img, SETA, W / 2, 1668 + dy, 0, 0.55, 1)   # adesivo de link logo abaixo (y≈1720–1830)
    return img.convert("RGB")


def render(fi):
    return quadro(fi / FPS).tobytes()


def main():
    DF.prepara()
    if "--frame" in sys.argv:
        ts = [float(a) for a in sys.argv[sys.argv.index("--frame") + 1:] if not a.startswith("--")]
        K.folha([quadro(t) for t in ts], os.path.join(D.OUT, "frames_polaroides.jpg"))
        return
    import numpy as np
    ev = [(T0 + k * PASSO, S.cartao(), 0.55) for k in range(len(POLAS))]
    com, sem = os.path.join(D.OUT, f"_{NOME}_com.wav"), os.path.join(D.OUT, f"_{NOME}_sem.wav")
    mus = S.musica_natal(DUR + 0.5)   # 7/dez: trilha nova (ela: 'sempre o mesmo fundo')
    S.grava(com, DUR, ev, mus, musica_ganho=0.5, fx_ganho=0.6)
    S.grava(sem, DUR, [(0.0, np.full(int(DUR * S.SR), 1e-4), 1.0)] + ev, None, fx_ganho=0.6)
    K.entrega(NOME, DUR, render, com, sem)
    print("ok", NOME, round(DUR, 1))


if __name__ == "__main__":
    main()
