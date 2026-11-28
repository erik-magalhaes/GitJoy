#!/usr/bin/env python3
"""Imagens do Domingo de Jogos de Natal (13/12) inspiradas nas referências de 28/nov (feitas do zero):

  enfeites  ref. dos enfeites pendurados no fundo vermelho: galho de pinheiro no alto e as CAIXAS dos jogos penduradas
            por fio dourado como enfeites, "Natal de Jogos" em letra cursiva.
  anota     ref. das letras recortadas + estrelinhas-adesivo: "ANOTA AÍ: 13/12" em letras de revista, estrelas
            brilhantes espalhadas, informações do evento.

Cada uma em post 1080x1350, quadrado 1080x1080 e story 1080x1920 (story com "reserve pelo link na bio").

    /usr/bin/python3 natal_imagens.py      # out/natal_imagens/
"""
import math
import os
import random

from PIL import Image, ImageDraw, ImageFilter

import natal_refs as R
from tarde import E, TB, W, MAR, PET, LAR, AMA, BR

ROOT = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(ROOT)
AC = os.path.join(REPO, "hobby-reels", "assets", "acervo")
SP = os.path.join(REPO, "promo", "assets", "spoiler")
OUT = os.path.join(R.OUT, "natal_imagens")
CAIXAS = [os.path.join(SP, "dixit_disney.png"), os.path.join(AC, "hitster.png"), os.path.join(AC, "flamecraft.png"),
          os.path.join(AC, "santorini.png"), os.path.join(AC, "sea_salt_paper.png")]


def fundo_veludo(h):
    """Vermelho profundo com luz no meio (cara de foto de produto)."""
    img = Image.new("RGBA", (W, h), (120, 14, 22, 255))
    luz = Image.new("L", (W, h), 0)
    ImageDraw.Draw(luz).ellipse((-150, h * 0.15, W + 150, h * 0.95), fill=255)
    luz = luz.filter(ImageFilter.GaussianBlur(240))
    return Image.composite(Image.new("RGBA", (W, h), (196, 36, 44, 255)), img, luz)


def galho(img, seed=1):
    """Galho de pinheiro no alto: agulhas em vários verdes saindo de 2 galhos diagonais."""
    rnd = random.Random(seed)
    d = ImageDraw.Draw(img)
    for (x0, y0, x1, y1) in ((-60, 40, W * 0.62, 150), (W + 60, 20, W * 0.35, 170), (-40, 150, W + 40, 90)):
        n = 120
        for k in range(n):
            u = k / n
            x, y = x0 + (x1 - x0) * u, y0 + (y1 - y0) * u
            for _ in range(9):
                a = rnd.uniform(0, 2 * math.pi)
                L = rnd.uniform(22, 48)
                c = rnd.choice([(18, 64, 34), (26, 84, 44), (36, 104, 56), (14, 52, 28)])
                d.line((x, y, x + L * math.cos(a), y + L * 0.7 * math.sin(a) + 6), fill=c, width=4)
        d.line((x0, y0, x1, y1), fill=(70, 44, 26), width=7)


def enfeite(caixa, h, rot):
    cx = E.jogo(caixa, h, int(h * 0.95))
    cap = Image.new("RGBA", (70, 40), (0, 0, 0, 0))
    cd = ImageDraw.Draw(cap)
    cd.rounded_rectangle((8, 8, 62, 38), 6, fill=R.DOURADO, outline=(150, 110, 40), width=3)
    cd.ellipse((25, -6, 45, 14), outline=R.DOURADO, width=4)
    im = Image.new("RGBA", (max(cx.width, 70), cx.height + 32), (0, 0, 0, 0))
    im.alpha_composite(cap, ((im.width - 70) // 2, 0))
    im.alpha_composite(cx, ((im.width - cx.width) // 2, 30))
    return im.rotate(rot, expand=True, resample=Image.BICUBIC)


def enfeites(h, story=False):
    img = fundo_veludo(h)
    galho(img)
    d = ImageDraw.Draw(img)
    xs = [150, 345, 540, 735, 930]
    fios = [260, 460, 330, 520, 280] if h > 1100 else [200, 330, 250, 360, 210]
    tam = 230 if h > 1100 else 190
    for k, (x, L) in enumerate(zip(xs, fios)):
        y0 = 120
        if story:
            L += 180
        d.line((x, y0, x, y0 + L), fill=R.DOURADO, width=3)
        e = enfeite(CAIXAS[k], tam, (-5, 4, -3, 5, -4)[k])
        img.alpha_composite(e, (int(x - e.width / 2), int(y0 + L - 12)))
    base = h - (560 if story else 380 if h > 1100 else 330)
    R.centro(img, R.titulo_cursivo(170), W / 2, base)
    sub = E.pilula("ESPECIAL DE NATAL · 13/12 · 13H ÀS 19H", 40, R.CREME, MAR, fonte_titulo=True)
    R.centro(img, sub, W / 2, base + 130)
    tx = E.texto("no Beca’s Café · R$ 40 (R$ 25 viram consumação)", 34, BR, 800, larg_max=1000)
    R.centro(img, tx, W / 2, base + 205)
    pl = E.pilula("SÓ 30 VAGAS · SÓ COM RESERVA", 38, R.VERDE, BR, fonte_titulo=True)
    R.centro(img, pl, W / 2, base + 285)
    if story:
        R.centro(img, E.pilula("RESERVE PELO LINK NA BIO", 42, AMA, MAR, fonte_titulo=True), W / 2, base + 400)
    return img.convert("RGB")


def papel(h, seed=4):
    img = Image.new("RGBA", (W, h), (250, 244, 230, 255))
    d = ImageDraw.Draw(img)
    rnd = random.Random(seed)
    for _ in range(14000):
        d.point((rnd.uniform(0, W), rnd.uniform(0, h)), fill=(234, 226, 208))
    return img


def anota(h, story=False):
    img = papel(h)
    rnd = random.Random(8)
    cores = [(214, 40, 46), R.DOURADO, (40, 90, 170), (190, 192, 198), R.VERDE]
    for k in range(16):  # estrelinhas nas bordas
        while True:
            x, y = rnd.uniform(40, W - 40), rnd.uniform(40, h - 40)
            if x < 170 or x > W - 170 or y < 200 or y > h - 150:
                break
        R.centro(img, R.estrela(rnd.uniform(22, 48), rnd.choice(cores), seed=k).rotate(rnd.uniform(-20, 20)), x, y)
    y = 230 if story else (150 if h > 1100 else 120)
    if story:
        y += 260
    a = R.palavra_recortada("ANOTA", 110, 21)
    b = R.palavra_recortada("AÍ:", 110, 31)
    ab = Image.new("RGBA", (a.width + b.width + 40, max(a.height, b.height)), (0, 0, 0, 0))
    ab.alpha_composite(a, (0, 0))
    ab.alpha_composite(b, (a.width + 40, 10))
    if ab.width > W - 120:
        ab = ab.resize((W - 120, int(ab.height * (W - 120) / ab.width)), Image.LANCZOS)
    R.centro(img, ab, W / 2, y)
    y += 250 if h > 1100 else 200
    n = R.palavra_recortada("13/12", 210, 44)
    n = n.resize((min(n.width, W - 120), int(n.height * min(n.width, W - 120) / n.width)), Image.LANCZOS)
    R.centro(img, n, W / 2, y)
    y += n.height / 2 + 60
    R.centro(img, E.pilula("ESPECIAL DE NATAL", 44, R.VERDE, BR, fonte_titulo=True), W / 2, y)
    y += 100
    d = ImageDraw.Draw(img)
    d.text((W / 2, y), "DOMINGO DE JOGOS", font=E.lilita(84), fill=LAR, anchor="mm", stroke_width=5, stroke_fill=MAR)
    y += 90
    d.text((W / 2, y), "13h às 19h · Beca’s Café · Mauá", font=E.fig(40, 800), fill=MAR, anchor="mm")
    y += 60
    d.text((W / 2, y), "R$ 40 (R$ 25 viram consumação)", font=E.fig(38, 700), fill=MAR, anchor="mm")
    y += 85
    R.centro(img, E.pilula("SÓ 30 VAGAS · SÓ COM RESERVA", 40, R.VERM, BR, fonte_titulo=True), W / 2, y)
    if story:
        R.centro(img, E.pilula("RESERVE PELO LINK NA BIO", 42, PET, BR, fonte_titulo=True), W / 2, y + 110)
    R.centro(img, TB.parceria(70), W / 2, h - (230 if story else 70))
    return img.convert("RGB")


def main():
    os.makedirs(OUT, exist_ok=True)
    for nome, f in (("enfeites", enfeites), ("anota", anota)):
        f(1350).save(os.path.join(OUT, f"{nome}_post.png"))
        f(1080).save(os.path.join(OUT, f"{nome}_quadrado.png"))
        f(1920, story=True).save(os.path.join(OUT, f"{nome}_story.png"))
    ims = [Image.open(os.path.join(OUT, f"{n}_{v}.png")) for n in ("enfeites", "anota") for v in ("post", "story")]
    sh = Image.new("RGB", (4 * 420, 750), "white")
    for k, im in enumerate(ims):
        im.thumbnail((410, 740))
        sh.paste(im, (k * 420, 0))
    sh.save(os.path.join(OUT, "previa.jpg"), quality=85)
    print("ok")


if __name__ == "__main__":
    main()
