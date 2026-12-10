#!/usr/bin/env python3
"""Carrossel "7 MOTIVOS PRA NÃO PERDER O DOMINGO DE JOGOS" (10/dez/2026, pedido dela: "motivos pelos quais você não pode
perder o evento, cada motivo relacionado com um jogo").
Conceito novo dentro do kit do evento: cada motivo é uma CARTA DE JOGO gigante (creme, borda vermelha, índice "#N" com
floco nos cantos, janela com a caixa OFICIAL, o motivo e uma frase que liga o motivo ao jogo). Fundo VERDE de Natal com
guarda-chuvinhas e pisca-pisca (os outros carrosséis do evento são vermelhos). Nada de mínimo de pessoas nem preço antigo.

    /usr/bin/python3 domingo_motivos.py     # out/domingo_motivos/01..09.png + stories/ + previa.jpg
"""
import os

from PIL import Image, ImageDraw, ImageFilter

import domingo as D
import domingo_carrossel as DC
import desafio_hitster as DH
import premio as P
from tarde import E, TB, W, MAR, PET, LAR, AMA, BR

DC.TEMA = "verde"
ROOT = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(ROOT)
PASTA = os.path.join(D.OUT, "domingo_motivos")
CW, CH = 1080, 1350
VERM = (196, 36, 44)
CREME = (255, 249, 236)
AC = os.path.join(REPO, "hobby-reels", "assets", "acervo")
RO = os.path.join(REPO, "roleta-reels", "assets")

MOTIVOS = [  # (motivo, frase que liga ao jogo, nome do jogo, caixa)
    ("TEM PRÊMIO NA MESA", "Durante a tarde rola o Desafio Hitster entre as mesas: quem acertar mais anos de música "
     "leva um 1, 2, 3, Lucha! pra casa.", "HITSTER", "hitster"),
    ("NÃO PRECISA SABER JOGAR", "Se você aprende o Taco Gato Cabra Queijo Pizza em 1 minuto, aprende qualquer um. "
     "E a gente ensina tudo na mesa.", "TACO GATO CABRA QUEIJO PIZZA", os.path.join(RO, "taco_gato.png")),
    ("TEM CAFÉ DE VERDADE", "No Coffee Rush você é o barista correndo contra a fila. No Beca’s, R$ 25 do ingresso viram "
     "consumação e o café vem até você.", "COFFEE RUSH", os.path.join(REPO, "coffee-reels", "assets", "caixa.png")),
    ("VOCÊ SAI COM AMIGOS NOVOS", "No Código Secreto os times se formam na hora. Chega sozinho e sai com uma dupla "
     "pra próxima.", "CÓDIGO SECRETO: IMAGENS",
     os.path.join(REPO, "hobby-reels", "assets", "caixas", "c_digo_secreto_imagens.png")),
    ("RISADA GARANTIDA", "No Say my Name cada um descreve do seu jeito, e as respostas mais absurdas viram as piadas "
     "da tarde.", "SAY MY NAME", os.path.join(AC, "say_my_name.png")),
    ("JOGOS QUE VOCÊ NUNCA VIU", "Tipo o Santorini: torres brancas, cúpulas azuis e um deus grego do seu lado. "
     "Tem mais de 30 jogos esperando na mesa.", "SANTORINI", os.path.join(AC, "santorini.png")),
    ("FECHA O ANO COM MAGIA", "Natal pede Dixit: Disney. Uma carta, uma história e a mesa inteira tentando adivinhar a "
     "sua.", "DIXIT: DISNEY", os.path.join(REPO, "promo", "assets", "spoiler", "dixit_disney.png")),
]


def caixa(path, h):
    im = DH.caixa(h) if path == "hitster" else Image.open(path).convert("RGBA")
    im = im.crop(im.getbbox())
    return im.resize((int(im.width * h / im.height), h), Image.LANCZOS)


def floco(s, cor=VERM):
    return DC.floco(s / 2, cor=cor)


def quebra(d, txt, fonte, larg):
    linhas, at = [], ""
    for p in txt.split():
        t = (at + " " + p).strip()
        if d.textlength(t, font=fonte) > larg and at:
            linhas.append(at)
            at = p
        else:
            at = t
    return linhas + [at]


def carta(k):
    motivo, frase, jogo, path = MOTIVOS[k]
    w, h = 820, 1100
    s = 16
    im = Image.new("RGBA", (w + s + 6, h + s + 6), (0, 0, 0, 0))
    sh = Image.new("RGBA", im.size, (0, 0, 0, 0))
    ImageDraw.Draw(sh).rounded_rectangle((s, s, s + w, s + h), 46, fill=(40, 20, 10, 170))
    im.alpha_composite(sh.filter(ImageFilter.GaussianBlur(6)))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((0, 0, w, h), 46, fill=CREME, outline=MAR, width=8)
    d.rounded_rectangle((22, 22, w - 22, h - 22), 32, outline=VERM, width=5)
    # índices nos cantos (o de baixo girado, como carta de baralho)
    idx = Image.new("RGBA", (130, 170), (0, 0, 0, 0))
    di = ImageDraw.Draw(idx)
    di.text((65, 52), f"#{k + 1}", font=E.lilita(70), fill=VERM, anchor="mm")
    f = floco(56)
    idx.alpha_composite(f, (int(65 - f.width / 2), 100))
    im.alpha_composite(idx, (36, 34))
    im.alpha_composite(idx.rotate(180), (w - 36 - 130, h - 34 - 170))
    # janela da arte com a caixa
    jx0, jy0, jx1, jy1 = 170, 70, w - 170, 520
    jan = Image.new("RGBA", (jx1 - jx0, jy1 - jy0), (0, 0, 0, 0))
    dj = ImageDraw.Draw(jan)
    dj.rounded_rectangle((0, 0, jan.width - 1, jan.height - 1), 30, fill=(231, 241, 232), outline=MAR, width=5)
    for r in range(0, 260, 40):
        dj.ellipse((jan.width / 2 - 60 - r, jan.height / 2 - 60 - r, jan.width / 2 + 60 + r, jan.height / 2 + 60 + r),
                   outline=(214, 230, 216), width=10)
    cx = caixa(path, 360)
    if cx.width > jan.width - 50:
        cx = cx.resize((jan.width - 50, int(cx.height * (jan.width - 50) / cx.width)), Image.LANCZOS)
    jan.alpha_composite(cx, (int(jan.width / 2 - cx.width / 2), int(jan.height / 2 - cx.height / 2)))
    im.alpha_composite(jan, (jx0, jy0))
    # motivo
    fm = E.lilita(70)
    linhas = quebra(d, motivo, fm, w - 140)
    y = 600
    for ln in linhas:
        d.text((w / 2, y), ln, font=fm, fill=VERM, anchor="mm", stroke_width=3, stroke_fill=MAR)
        y += 76
    # frase
    ff = E.fig(36, 700)
    y += 20
    for ln in quebra(d, frase, ff, w - 160):
        d.text((w / 2, y), ln, font=ff, fill=MAR, anchor="mm")
        y += 48
    pil = E.pilula(jogo, 30 if len(jogo) < 22 else 26, PET, BR, fonte_titulo=True)
    im.alpha_composite(pil, (int(w / 2 - pil.width / 2), h - 120))
    return im


def base():
    return DC.base()


def t_capa():
    img = base()
    for i, (dx, rot) in enumerate(((-210, 12), (0, 0), (210, -12))):
        c = carta((0, 1, 2)[i]).resize((350, 471), Image.LANCZOS)
        E.cola(img, c, 540 + dx * 1.12, 640 + abs(dx) * 0.15, rot, 1, 1)
    E.cola(img, E.pilula("DOMINGO DE JOGOS · ESPECIAL DE NATAL", 34, VERM, BR, fonte_titulo=True), 540, 330, 1, 1, 1)
    E.cola(img, E.titulo("7 MOTIVOS PRA\nNÃO PERDER!", 104, AMA), 540, 1000, -2, 1, 1)
    E.cola(img, E.pilula("DOMINGO, 13/12 · 13H ÀS 19H · BECA’S CAFÉ", 32, BR, MAR, fonte_titulo=True), 540, 1155, 1,
           1, 1)
    E.cola(img, E.pilula("ARRASTA PRO LADO!", 30, AMA, MAR, fonte_titulo=True), 540, 1250, -1, 1, 1)
    return img.convert("RGB")


def t_motivo(k):
    img = base()
    E.cola(img, carta(k), 540, 790, -1.5 if k % 2 else 1.5, 0.9, 1)
    return img.convert("RGB")


def t_final():
    img = base()
    E.cola(img, TB.parceria(90), 540, 300, 0, 1, 1)
    E.cola(img, E.titulo("BORA JOGAR?", 110, AMA), 540, 450, -2, 1, 1)
    E.cola(img, D.card(), 540, 790, 0, 0.95, 1)
    E.cola(img, E.pilula("RESERVE PELO LINK NA BIO", 38, VERM, BR, fonte_titulo=True), 540, 1140, -1,
           1, 1)
    E.cola(img, E.pilula("Qual motivo te convenceu? Comenta aqui!", 34, BR, MAR), 540, 1230, 1, 1, 1)
    return img.convert("RGB")


TELAS = [t_capa] + [lambda k=k: t_motivo(k) for k in range(len(MOTIVOS))] + [t_final]


def main():
    os.makedirs(os.path.join(PASTA, "stories"), exist_ok=True)
    ims = [f() for f in TELAS]
    for k, im in enumerate(ims):
        im.save(os.path.join(PASTA, f"{k + 1:02d}.png"))
        DC.story_de(im, k == len(ims) - 1).save(os.path.join(PASTA, "stories", f"story_{k + 1:02d}.png"))
    sh = Image.new("RGB", (5 * 270, 2 * 338), "white")
    for k, im in enumerate(ims):
        sh.paste(im.resize((270, 338)), (k % 5 * 270, k // 5 * 338))
    sh.save(os.path.join(PASTA, "previa.jpg"), quality=90)
    print("ok", PASTA)


if __name__ == "__main__":
    main()
